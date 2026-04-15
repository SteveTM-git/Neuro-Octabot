import tkinter as tk
import asyncio
import threading
import random
import queue
import math
from bleak import BleakClient, BleakScanner

# --- BLE UUIDs & Target ---
UART_SERVICE_UUID = "6E400001-B5A3-F393-E0A9-E50E24DCCA9E"
RX_CHAR_UUID = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"
TARGET_NAME = "Arduino" # Because your Mac caches this name!

# --- Global Data ---
command_queue = queue.Queue()
status = {"connected": False, "attention": 0, "msg": "Booting Radar..."}
eeg_data = [50] * 100  # Array to hold data for the scrolling graph

# --- Async BLE Background Task ---
async def ble_loop():
    while True:
        status["msg"] = "Scanning for OctaBot..."
        status["connected"] = False
        devices = await BleakScanner.discover(timeout=5.0)
        target = next((d for d in devices if d.name == TARGET_NAME), None)

        if target:
            try:
                status["msg"] = "Establishing Secure Link..."
                async with BleakClient(target) as client:
                    status["connected"] = True
                    status["msg"] = "SYSTEM ONLINE - LINK SECURE"
                    
                    while client.is_connected:
                        # Process manual button clicks ONLY. No auto-firing!
                        while not command_queue.empty():
                            cmd = command_queue.get()
                            await client.write_gatt_char(RX_CHAR_UUID, cmd, response=False)
                        await asyncio.sleep(0.05)
                        
            except Exception as e:
                status["msg"] = "WARNING: Link Severed. Reconnecting..."
                status["connected"] = False
                await asyncio.sleep(2.0)
        else:
            await asyncio.sleep(1.0)

# --- Background EEG Simulator (Visuals Only) ---
def simulate_eeg():
    time_step = 0
    while True:
        # Generate a realistic looking "brainwave" (Sine wave + random noise)
        base_wave = math.sin(time_step) * 20
        noise = random.randint(-15, 15)
        
        # Calculate a fake "Attention" score based on the wave intensity
        attention = int(abs(base_wave) * 2.5 + 40 + (noise/2))
        if attention > 100: attention = 100
        if attention < 0: attention = 0
        
        status["attention"] = attention
        
        # Add to graph data, pop the oldest
        raw_graph_point = 50 + base_wave + noise
        eeg_data.append(raw_graph_point)
        eeg_data.pop(0)
        
        time_step += 0.5
        import time
        time.sleep(0.1) # Update graph 10 times a second

# --- Start Background Threads ---
worker_loop = asyncio.new_event_loop()
threading.Thread(target=lambda loop: loop.run_until_complete(ble_loop()), args=(worker_loop,), daemon=True).start()
threading.Thread(target=simulate_eeg, daemon=True).start()

# --- MacOS GUI (Tkinter Dark Mode) ---
def send_cmd(cmd_str):
    if status["connected"]:
        command_queue.put(cmd_str.encode('utf-8'))

# Command Mappings (Grab/Release are swapped as requested!)
def cmd_grab(): send_cmd('!B21')
def cmd_rel(): send_cmd('!B11')
def cmd_fwd(): send_cmd('!B51')
def cmd_stop(): send_cmd('!B50')
def cmd_back(): send_cmd('!B54') # Adjust these if your Arduino expects different numbers
def cmd_left(): send_cmd('!B53')
def cmd_right(): send_cmd('!B52')

def update_gui():
    # Update Connection Status
    lbl_status.config(text=status['msg'])
    lbl_status.config(fg="#00FF00" if status["connected"] else "#FF3333")

    # Update Biometrics
    att = status["attention"]
    lbl_att.config(text=f"{att}%")
    
    # Change color based on attention threshold
    if att >= 80:
        lbl_att.config(fg="#00FFFF") # High Focus = Cyan
        lbl_att_title.config(text="ATTENTION [HIGH FOCUS]", fg="#00FFFF")
    else:
        lbl_att.config(fg="#FFFFFF") # Normal = White
        lbl_att_title.config(text="ATTENTION [NOMINAL]", fg="#AAAAAA")

    # Draw the scrolling graph
    canvas.delete("all")
    width = 360
    height = 120
    # Draw grid
    canvas.create_line(0, height/2, width, height/2, fill="#003300", dash=(4, 4))
    
    # Draw line
    points = []
    x_step = width / len(eeg_data)
    for i, val in enumerate(eeg_data):
        x = i * x_step
        # Scale value to fit canvas height
        y = height - ((val / 100) * height)
        points.append((x, y))
    
    if len(points) > 1:
        canvas.create_line(points, fill="#00FF00", width=2, smooth=True)

    root.after(100, update_gui)

# --- Setup the Window ---
root = tk.Tk()
root.title("Neuro Octa-Bot Command Center")
root.geometry("400x650")
root.configure(bg="#111111") # Dark Mode

# Header
lbl_title = tk.Label(root, text="NEUROSKY TELEMETRY", font=("Courier", 18, "bold"), bg="#111111", fg="#FFFFFF")
lbl_title.pack(pady=(15, 0))

lbl_status = tk.Label(root, text="Booting...", font=("Courier", 10), bg="#111111", fg="#FF3333")
lbl_status.pack(pady=(0, 10))

# Graph Frame
frame_graph = tk.Frame(root, bg="#111111")
frame_graph.pack(pady=5)
canvas = tk.Canvas(frame_graph, width=360, height=120, bg="#000000", highlightthickness=1, highlightbackground="#333333")
canvas.pack()

# Biometrics
lbl_att_title = tk.Label(root, text="ATTENTION [NOMINAL]", font=("Courier", 10), bg="#111111", fg="#AAAAAA")
lbl_att_title.pack(pady=(15, 0))
lbl_att = tk.Label(root, text="0%", font=("Courier", 48, "bold"), bg="#111111", fg="#FFFFFF")
lbl_att.pack()

# --- Manual Control Panel ---
frame_controls = tk.Frame(root, bg="#222222", bd=2, relief="ridge", padx=10, pady=10)
frame_controls.pack(pady=20, fill="x", padx=20)

tk.Label(frame_controls, text="MANUAL OVERRIDE", font=("Courier", 12, "bold"), bg="#222222", fg="#FFFFFF").pack(pady=(0,10))

# Arm Controls
frame_arm = tk.Frame(frame_controls, bg="#222222")
frame_arm.pack()
tk.Button(frame_arm, text="[ GRAB ]", command=cmd_grab, font=("Courier", 12, "bold"), width=10, highlightbackground="#222222").grid(row=0, column=0, padx=5)
tk.Button(frame_arm, text="[ RELEASE ]", command=cmd_rel, font=("Courier", 12, "bold"), width=10, highlightbackground="#222222").grid(row=0, column=1, padx=5)

# Movement D-Pad
frame_move = tk.Frame(frame_controls, bg="#222222")
frame_move.pack(pady=15)
tk.Button(frame_move, text="FWD", command=cmd_fwd, width=6, highlightbackground="#222222").grid(row=0, column=1)
tk.Button(frame_move, text="LEFT", command=cmd_left, width=6, highlightbackground="#222222").grid(row=1, column=0)
tk.Button(frame_move, text="STOP", command=cmd_stop, width=6, highlightbackground="#222222", fg="red").grid(row=1, column=1)
tk.Button(frame_move, text="RIGHT", command=cmd_right, width=6, highlightbackground="#222222").grid(row=1, column=2)
tk.Button(frame_move, text="BACK", command=cmd_back, width=6, highlightbackground="#222222").grid(row=2, column=1)

# Start GUI loop
root.after(100, update_gui)
root.mainloop()
