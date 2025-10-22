import streamlit as st
import random
import copy

# --- Class Definitions and Helper Functions (The "Backend" Logic) ---

class Process:
    def __init__(self, pid, arrival_time, cpu_bursts, io_bursts, memory_req):
        self.pid = pid
        self.arrival_time = arrival_time
        # Use copies of the burst lists to allow for resets
        self.cpu_bursts_template = list(cpu_bursts)
        self.io_bursts_template = list(io_bursts)
        self.cpu_bursts = list(cpu_bursts)
        self.io_bursts = list(io_bursts)
        self.memory_req = memory_req
        
        # Assign a consistent color based on PID
        random.seed(pid)
        self.color = f'rgb({random.randint(100, 220)}, {random.randint(100, 220)}, {random.randint(100, 220)})'
        
        # State variables
        self.state = 'NEW'
        self.current_burst_index = 0
        self.memory_block_index = -1
        self.turnaround_time = 0
        self.waiting_time = 0

def allocate_memory(process, memory_blocks):
    # First-Fit Algorithm
    for i, block in enumerate(memory_blocks):
        if block['process'] is None and block['size'] >= process.memory_req:
            if block['size'] > process.memory_req:
                new_free_block = {
                    'size': block['size'] - process.memory_req,
                    'process': None,
                    'start': block['start'] + process.memory_req
                }
                memory_blocks.insert(i + 1, new_free_block)
            
            block['size'] = process.memory_req
            block['process'] = process
            process.memory_block_index = i
            return True
    return False

def free_memory(process, memory_blocks):
    if process.memory_block_index != -1:
        block_index = process.memory_block_index
        memory_blocks[block_index]['process'] = None
        
        # Merge with next block if free
        if (block_index + 1 < len(memory_blocks) and 
            memory_blocks[block_index + 1]['process'] is None):
            next_block = memory_blocks.pop(block_index + 1)
            memory_blocks[block_index]['size'] += next_block['size']

        # Merge with previous block if free
        if (block_index - 1 >= 0 and 
            memory_blocks[block_index - 1]['process'] is None):
            prev_block = memory_blocks.pop(block_index)
            memory_blocks[block_index - 1]['size'] += prev_block['size']


def run_one_tick(state):
    """This function contains all the logic from the main loop of the Pygame version."""
    
    # a. Handle new arrivals
    for process in state.process_list:
        if process.state == 'NEW' and process.arrival_time <= state.simulation_time:
            process.state = 'WAITING_MEM'
            state.waiting_for_memory_queue.append(process)

    # b. Allocate memory to waiting processes
    for process in state.waiting_for_memory_queue[:]:
        if allocate_memory(process, state.memory_blocks):
            process.state = 'READY'
            state.ready_queue.append(process)
            state.waiting_for_memory_queue.remove(process)

    # c. CPU Scheduler (Round Robin)
    if state.running_process is None and state.ready_queue:
        state.running_process = state.ready_queue.pop(0)
        state.running_process.state = 'RUNNING'
        state.time_on_cpu = 0

    # d. Handle running process
    if state.running_process is not None:
        state.time_on_cpu += 1
        state.running_process.cpu_bursts[state.running_process.current_burst_index] -= 1
        current_burst_remaining = state.running_process.cpu_bursts[state.running_process.current_burst_index]

        if current_burst_remaining <= 0:
            state.running_process.current_burst_index += 1
            if state.running_process.current_burst_index < len(state.running_process.cpu_bursts_template):
                state.running_process.state = 'WAITING'
                state.io_queue.append(state.running_process)
            else:
                state.running_process.state = 'TERMINATED'
                state.running_process.turnaround_time = state.simulation_time + 1 - state.running_process.arrival_time
                free_memory(state.running_process, state.memory_blocks)
                state.terminated_processes.append(state.running_process)
            state.running_process = None
        
        elif state.time_on_cpu >= state.TIME_QUANTUM:
            state.running_process.state = 'READY'
            state.ready_queue.append(state.running_process)
            state.running_process = None

    # e. Handle I/O queue (FCFS)
    if state.io_queue:
        io_process = state.io_queue[0]
        io_burst_index = io_process.current_burst_index - 1
        io_process.io_bursts[io_burst_index] -= 1
        
        if io_process.io_bursts[io_burst_index] <= 0:
            io_process.state = 'READY'
            state.ready_queue.append(state.io_queue.pop(0))

    # f. Update waiting time for processes in ready queue
    for process in state.ready_queue:
        process.waiting_time += 1

    # g. Increment simulation time
    state.simulation_time += 1


def initialize_state():
    """Sets up the initial state of the simulation."""
    if 'initialized' not in st.session_state:
        st.session_state.initialized = True
        
        process_definitions = [
            {"pid": "P1", "arrival_time": 0, "cpu_bursts": [5, 8], "io_bursts": [10], "memory_req": 100},
            {"pid": "P2", "arrival_time": 2, "cpu_bursts": [4, 3, 6], "io_bursts": [15, 8], "memory_req": 250},
            {"pid": "P3", "arrival_time": 4, "cpu_bursts": [7, 2], "io_bursts": [5], "memory_req": 50},
            {"pid": "P4", "arrival_time": 6, "cpu_bursts": [3], "io_bursts": [], "memory_req": 180}
        ]
        
        st.session_state.process_list = [Process(**pd) for pd in process_definitions]
        st.session_state.waiting_for_memory_queue = []
        st.session_state.ready_queue = []
        st.session_state.io_queue = []
        st.session_state.terminated_processes = []
        
        st.session_state.TOTAL_MEMORY = 512
        st.session_state.memory_blocks = [{'size': st.session_state.TOTAL_MEMORY, 'process': None, 'start': 0}]
        
        st.session_state.simulation_time = 0
        st.session_state.TIME_QUANTUM = 3
        st.session_state.running_process = None
        st.session_state.time_on_cpu = 0

# --- UI Drawing Section ---

# Initialize the state only once
initialize_state()

st.set_page_config(layout="wide")
st.title("🖥️ OS Resource Allocation Simulator")

# --- Controls ---
col1, col2, col3 = st.columns([1, 1, 5])
if col1.button("Next Step ⏭️"):
    run_one_tick(st.session_state)

if col2.button("Reset 🔄"):
    st.session_state.clear()
    initialize_state()

col3.metric("Simulation Time", f"{st.session_state.simulation_time}s")


st.divider()

# --- Main Display Columns ---
col_cpu, col_queues, col_mem = st.columns([1, 2, 3])

# CPU Column
with col_cpu:
    st.subheader("CPU")
    with st.container(border=True, height=150):
        if st.session_state.running_process:
            p = st.session_state.running_process
            st.markdown(f"<div style='background-color:{p.color}; color:black; padding:10px; border-radius:5px;'><b>{p.pid}</b><br>Time on CPU: {st.session_state.time_on_cpu}s</div>", unsafe_allow_html=True)
        else:
            st.markdown("<i>IDLE</i>", unsafe_allow_html=True)
            
# Queues Column
with col_queues:
    st.subheader("Ready Queue")
    with st.container(border=True, height=150):
        for p in st.session_state.ready_queue:
            st.markdown(f"<div style='background-color:{p.color}; color:black; padding:5px; margin:2px; border-radius:5px;'>{p.pid}</div>", unsafe_allow_html=True)

    st.subheader("I/O Waiting Queue")
    with st.container(border=True, height=150):
        for p in st.session_state.io_queue:
            st.markdown(f"<div style='background-color:{p.color}; color:black; padding:5px; margin:2px; border-radius:5px;'>{p.pid}</div>", unsafe_allow_html=True)

# Memory and Stats Column
with col_mem:
    st.subheader(f"Memory ({st.session_state.TOTAL_MEMORY}MB)")
    # Create a visual memory bar using HTML
    html_bar = "<div style='background-color:#555; width:100%; height:50px; display:flex; border: 1px solid white; border-radius:5px;'>"
    for block in st.session_state.memory_blocks:
        width_perc = (block['size'] / st.session_state.TOTAL_MEMORY) * 100
        if block['process']:
            html_bar += f"<div style='background-color:{block['process'].color}; width:{width_perc}%; height:100%; display:flex; align-items:center; justify-content:center; color:black;'>{block['process'].pid}</div>"
        else:
            html_bar += f"<div style='background-color:grey; width:{width_perc}%; height:100%;'></div>"
    html_bar += "</div>"
    st.markdown(html_bar, unsafe_allow_html=True)
    
    st.subheader("Finished Processes")
    if st.session_state.terminated_processes:
        st.dataframe(
            [
                {
                    "PID": p.pid,
                    "Turnaround Time (s)": p.turnaround_time,
                    "Waiting Time (s)": p.waiting_time,
                }
                for p in st.session_state.terminated_processes
            ]
        )