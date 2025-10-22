import pygame
import random

# 1. Initialize Pygame
pygame.init()

# -- Define constants: colors and fonts --
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
DARK_BLUE = (20, 30, 40)
GRAY = (100, 100, 100)

main_font = pygame.font.Font(None, 30)
title_font = pygame.font.Font(None, 40)
small_font = pygame.font.Font(None, 20)


# -- Blueprint for creating processes --
class Process:
    def __init__(self, pid, arrival_time, cpu_bursts, io_bursts, memory_req):
        self.pid = pid
        self.arrival_time = arrival_time
        self.cpu_bursts = list(cpu_bursts)
        self.io_bursts = list(io_bursts)
        self.memory_req = memory_req
        
        self.color = (random.randint(100, 255), random.randint(100, 255), random.randint(100, 255))
        
        self.state = 'NEW'
        self.current_burst_index = 0
        self.memory_block_index = -1
        
        # Statistics variables
        self.turnaround_time = 0
        self.waiting_time = 0
        
    def __repr__(self):
        return f"Process({self.pid})"


# -- Set up the display window --
screen_width = 800
screen_height = 600
screen = pygame.display.set_mode((screen_width, screen_height))
pygame.display.set_caption("My OS Simulator")

def draw_text(text, font, color, surface, x, y):
    text_obj = font.render(text, True, color)
    text_rect = text_obj.get_rect()
    text_rect.topleft = (x, y)
    surface.blit(text_obj, text_rect)


# -- Create the list of processes to simulate --
process_list = [
    Process(pid="P1", arrival_time=0, cpu_bursts=[5, 8], io_bursts=[10], memory_req=100),
    Process(pid="P2", arrival_time=2, cpu_bursts=[4, 3, 6], io_bursts=[15, 8], memory_req=250),
    Process(pid="P3", arrival_time=4, cpu_bursts=[7, 2], io_bursts=[5], memory_req=50),
    Process(pid="P4", arrival_time=6, cpu_bursts=[3], io_bursts=[], memory_req=180)
]
waiting_for_memory_queue = []

# -- Memory Management Setup --
TOTAL_MEMORY = 512
memory_blocks = [{'size': TOTAL_MEMORY, 'process': None, 'start': 0}]

def allocate_memory(process):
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

def free_memory(process):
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


# -- Initialize simulation variables --
simulation_time = 0
clock = pygame.time.Clock()
ready_queue = []
io_queue = []
terminated_processes = []

TIME_QUANTUM = 3
running_process = None
time_on_cpu = 0


# -- Main simulation loop --
running = True
while running:
    clock.tick(1) 
    
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # -- Simulation Logic Section --
    
    # a. Handle new arrivals
    for process in process_list:
        if process.state == 'NEW' and process.arrival_time <= simulation_time:
            process.state = 'WAITING_MEM'
            waiting_for_memory_queue.append(process)

    # b. Allocate memory to waiting processes
    for process in waiting_for_memory_queue[:]:
        if allocate_memory(process):
            process.state = 'READY'
            ready_queue.append(process)
            waiting_for_memory_queue.remove(process)

    # c. CPU Scheduler
    if running_process is None and ready_queue:
        running_process = ready_queue.pop(0)
        running_process.state = 'RUNNING'
        time_on_cpu = 0

    # d. Handle running process
    if running_process is not None:
        time_on_cpu += 1
        running_process.cpu_bursts[running_process.current_burst_index] -= 1
        current_burst_remaining = running_process.cpu_bursts[running_process.current_burst_index]

        if current_burst_remaining <= 0:
            running_process.current_burst_index += 1
            if running_process.current_burst_index < len(running_process.cpu_bursts):
                running_process.state = 'WAITING'
                io_queue.append(running_process)
            else:
                running_process.state = 'TERMINATED'
                running_process.turnaround_time = simulation_time + 1 - running_process.arrival_time
                free_memory(running_process)
                terminated_processes.append(running_process)
            running_process = None
        
        elif time_on_cpu >= TIME_QUANTUM:
            running_process.state = 'READY'
            ready_queue.append(running_process)
            running_process = None

    # e. Handle I/O queue
    if io_queue:
        io_process = io_queue[0]
        io_burst_index = io_process.current_burst_index - 1
        io_process.io_bursts[io_burst_index] -= 1
        
        if io_process.io_bursts[io_burst_index] <= 0:
            io_process.state = 'READY'
            ready_queue.append(io_queue.pop(0))

    # f. Update waiting time for processes in ready queue
    for process in ready_queue:
        process.waiting_time += 1

    # g. Increment simulation time
    simulation_time += 1

    # -- Drawing Section --
    screen.fill(DARK_BLUE)
    draw_text("Resource Allocation Simulator", title_font, WHITE, screen, 200, 20)
    draw_text(f"Time: {simulation_time}s", main_font, WHITE, screen, 650, 30)
    
    # CPU
    draw_text("CPU", main_font, WHITE, screen, 80, 80)
    pygame.draw.rect(screen, WHITE, (50, 110, 100, 80), 2)
    if running_process:
        pygame.draw.rect(screen, running_process.color, (60, 125, 80, 50))
        draw_text(running_process.pid, main_font, BLACK, screen, 85, 140)

    # Ready Queue
    draw_text("Ready Queue", main_font, WHITE, screen, 300, 80)
    pygame.draw.rect(screen, WHITE, (250, 110, 300, 80), 2)
    for i, process in enumerate(ready_queue):
        pygame.draw.rect(screen, process.color, (260 + i*60, 125, 50, 50))
        draw_text(process.pid, main_font, BLACK, screen, 270 + i*60, 140)

    # I/O Queue
    draw_text("I/O Waiting Queue", main_font, WHITE, screen, 300, 230)
    pygame.draw.rect(screen, WHITE, (250, 260, 300, 80), 2)
    for i, process in enumerate(io_queue):
        pygame.draw.rect(screen, process.color, (260 + i*60, 275, 50, 50))
        draw_text(process.pid, main_font, BLACK, screen, 270 + i*60, 290)

    # Memory Bar
    draw_text(f"Memory ({TOTAL_MEMORY}MB)", main_font, WHITE, screen, 80, 400)
    pygame.draw.rect(screen, WHITE, (50, 430, 700, 50), 2)
    current_x = 50
    for block in memory_blocks:
        block_width = (block['size'] / TOTAL_MEMORY) * 700
        if block['process']:
            pygame.draw.rect(screen, block['process'].color, (current_x, 430, block_width, 50))
            draw_text(block['process'].pid, small_font, BLACK, screen, current_x + 5, 445)
        else:
            pygame.draw.rect(screen, GRAY, (current_x, 430, block_width, 50))
        current_x += block_width
    
    # Statistics Box
    draw_text("Finished Processes", main_font, WHITE, screen, 50, 500)
    pygame.draw.rect(screen, WHITE, (50, 530, 700, 60), 2)
    for i, process in enumerate(terminated_processes):
        stats_text = f"{process.pid}: TT={process.turnaround_time}s, WT={process.waiting_time}s"
        draw_text(stats_text, small_font, WHITE, screen, 60 + i * 200, 545)
    
    pygame.display.flip()

pygame.quit()