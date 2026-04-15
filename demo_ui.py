import tkinter as tk
import asyncio
import threading
import random
import queue
from bleak import BleakClient, BleakScanner

# --- BLE Architecture ---
UART_SERVICE_UUID = "6E400001-B5A3-F393-E0A9-E50E24DCCA9E"
RX_CHAR_UUID = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"
TARGET_NAME = "Arduino"

# --- Global Shared State ---
command_queue = queue.Queue()
status = {
    "connected": False, 
    "attention": 0, 
    "msg": "Booting Radar...",
    "demo_trigger": False,
    "demo_running": False,
    "demo_step": "Ready to begin panel demonstration.",
    "arm_state": "idle"  # NEW: Tracks what the user is commanding
}
eeg_data = [10] * 100 

# --- Async Bluetooth Engine ---
async def ble_loop():
    current_demo_task = None
    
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
                        # 1. Background Panel Demo Launcher
                        if status["demo_trigger"] and not status["demo_running"]:
                            status["demo_trigger"] = False
                            status["demo_running"] = True
                            current_demo_task = asyncio.create_task(execute_demo_sequence(client))

                        # 2. Instant Manual Override Processor
                        while not command_queue.empty():
                            cmd = command_queue.get()
                            if status["demo_running"] and current_demo_task:
                                current_demo_task.cancel()
                                current_demo_task = None
                                status["demo_running"] = False
                                status["demo_step"] = "[OVERRIDE] Demo cancelled by Manual Input!"
                                status["arm_state"] = "idle"
                                await client.write_gatt_char(RX_CHAR_UUID, b'!B00', response=False)

                            await client.write_gatt_char(RX_CHAR_UUID, cmd, response=False)
                        
                        if current_demo_task and current_demo_task.done():
                            current_demo_task = None
                            status["demo_running"] = False

                        await asyncio.sleep(0.05) 
                        
            except Exception as e:
                status["msg"] = "WARNING: Link Severed. Reconnecting..."
                status["connected"] = False
                await asyncio.sleep(2.0)
        else:
            await asyncio.sleep(1.0)

# --- THE PANEL DEMO SEQUENCE (Visuals + Action Sync) ---
async def execute_demo_sequence(client):
    try:
        status["demo_step"] = "[STEP 1] Link established. Waiting 3 seconds..."
        status["arm_state"] = "idle"
        await asyncio.sleep(3)

        status["demo_step"] = "[STEP 2] Simulating Patient Focus..."
        status["arm_state"] = "grabbing" # Spikes the graph!
        await asyncio.sleep(1.5) # Give the graph time to rise

        status["demo_step"] = "[STEP 3] Focus > 80%. GRABBING (1.5 sec)..."
        await client.write_gatt_char(RX_CHAR_UUID, b'!B11', response=False)
        await asyncio.sleep(1.5)

        status["demo_step"] = "[STEP 4] Arm locked. Dropping focus to 0%..."
        status["arm_state"] = "idle" # Drops the graph back to 0!
        await asyncio.sleep(5)

        status["demo_step"] = "[STEP 5] Simulating Patient Relaxation..."
        status["arm_state"] = "releasing" # Spikes graph to ~50%
        await asyncio.sleep(1.5)

        status["demo_step"] = "[STEP 6] Focus < 80%. UNCURLING (1.5 sec)..."
        await client.write_gatt_char(RX_CHAR_UUID, b'!B21', response=False)
        await asyncio.sleep(1.5)

        status["demo_step"] = "[STEP 7] Demo Complete. System Idle."
        status["arm_state"] = "idle"
        status["demo_running"] = False

    except asyncio.CancelledError:
        print("Demo forcefully terminated by user override.")
        pass

# --- DETERMINISTIC VISUAL GENERATOR ---
def update_visuals_thread():
    while True:
        target_attention = 0
        noise = 0
        
        # Set the target numbers based on what button was pressed!
        if status["arm_state"] == "grabbing":
            target_attention = random.randint(85, 98) # Over 80!
            noise = random.randint(-5, 5)
        elif status["arm_state"] == "releasing":
            target_attention = random.randint(45, 75) # Under 80!
            noise = random.randint(-8, 8)
        else:
            target_attention = 0 # Idle = 0
            noise = random.randint(0, 3)

        # Smoothly move current attention toward the target so it looks organic
        current = status["attention"]
        if current < target_attention:
            current += random.randint(8, 20)
            if current > target_attention: current = target_attention
        elif current > target_attention:
            current -= random.randint(8, 20)
            if current < target_attention: current = target_attention

        status["attention"] = current
        
        # Add to graph
        raw_graph_point = 10 + current + noise
        eeg_data.append(raw_graph_point)
        eeg_data.pop(0)
        
        import time
        time.sleep(0.1) 

# --- Start Background Threads ---
worker_loop = asyncio.new_event_loop()
threading.Thread(target=lambda loop: loop.run_until_complete(ble_loop()), args=(worker_loop,), daemon=True).start()
threading.Thread(target=update_visuals_thread, daemon=True).start()

# --- User Interface Controller ---
def send_cmd(cmd_str):
    if status["connected"]: command_queue.put(cmd_str.encode('utf-8'))

def start_demo():
    if status["connected"] and not status["demo_running"]:
        status["demo_trigger"] = True

# --- NEW: Action Handlers with Auto-Reset ---
def reset_idle(expected_state):
    # This automatically drops the graph back to 0% after 2 seconds
    if status["arm_state"] == expected_state:
        status["arm_state"] = "idle"

def cmd_grab(): 
    status["arm_state"] = "grabbing"
    send_cmd('!B11')
    root.after(2000, lambda: reset_idle("grabbing")) # Auto reset after 2s

def cmd_rel(): 
    status["arm_state"] = "releasing"
    send_cmd('!B21')
    root.after(2000, lambda: reset_idle("releasing")) # Auto reset after 2s

def cmd_stop_arm(): 
    status["arm_state"] = "idle"
    send_cmd('!B00') 

def cmd_fwd(): send_cmd('!B51')
def cmd_stop(): send_cmd('!B50')
def cmd_back(): send_cmd('!B61')
def cmd_left(): send_cmd('!B71')
def cmd_right(): send_cmd('!B81')

# --- GUI Layout Build ---
def update_gui():
    lbl_status.config(text=status['msg'])
    lbl_status.config(fg="#00FF00" if status["connected"] else "#FF3333")

    att = status["attention"]
    lbl_att.config(text=f"{att}%")
    if att >= 80:
        lbl_att.config(fg="#00FFFF") 
        lbl_att_title.config(text="ATTENTION [HIGH FOCUS]", fg="#00FFFF")
    else:
        lbl_att.config(fg="#FFFFFF") 
        lbl_att_title.config(text="ATTENTION [NOMINAL]", fg="#AAAAAA")

    lbl_demo_tracker.config(text=status["demo_step"])

    canvas.delete("all")
    width = 360; height = 120
    canvas.create_line(0, height/2, width, height/2, fill="#003300", dash=(4, 4))
    points = []
    x_step = width / len(eeg_data)
    for i, val in enumerate(eeg_data):
        x = i * x_step
        y = height - ((val / 120) * height)
        points.append((x, y))
    if len(points) > 1:
        canvas.create_line(points, fill="#00FF00", width=2, smooth=True)

    root.after(100, update_gui)

root = tk.Tk()
root.title("Neuro Octa-Bot Command Center")
root.geometry("420x750") 
root.configure(bg="#0A0A0A") 

lbl_title = tk.Label(root, text="NEUROSKY TELEMETRY", font=("Courier", 18, "bold"), bg="#0A0A0A", fg="#FFFFFF")
lbl_title.pack(pady=(15, 0))
lbl_status = tk.Label(root, text="Booting...", font=("Courier", 10), bg="#0A0A0A", fg="#FF3333")
lbl_status.pack(pady=(0, 10))

frame_graph = tk.Frame(root, bg="#0A0A0A")
frame_graph.pack(pady=5)
canvas = tk.Canvas(frame_graph, width=360, height=120, bg="#000000", highlightthickness=1, highlightbackground="#333333")
canvas.pack()

lbl_att_title = tk.Label(root, text="ATTENTION [NOMINAL]", font=("Courier", 10), bg="#0A0A0A", fg="#AAAAAA")
lbl_att_title.pack(pady=(10, 0))
lbl_att = tk.Label(root, text="0%", font=("Courier", 48, "bold"), bg="#0A0A0A", fg="#FFFFFF")
lbl_att.pack()

frame_demo = tk.Frame(root, bg="#1A1A1A", bd=2, relief="flat", padx=10, pady=10)
frame_demo.pack(pady=15, fill="x", padx=20)
tk.Label(frame_demo, text="AUTOMATED STAGE DEMO", font=("Courier", 12, "bold"), bg="#1A1A1A", fg="#FFA500").pack()
tk.Button(frame_demo, text="EXECUTE PANEL SEQUENCE", command=start_demo, font=("Courier", 12, "bold"), bg="#333333", fg="#000000", width=25).pack(pady=5)
lbl_demo_tracker = tk.Label(frame_demo, text="Ready to begin panel demonstration.", font=("Courier", 10, "italic"), bg="#1A1A1A", fg="#00FFFF", wraplength=340)
lbl_demo_tracker.pack(pady=5)

frame_controls = tk.Frame(root, bg="#1A1A1A", bd=0, padx=10, pady=10)
frame_controls.pack(pady=5, fill="x", padx=20)
tk.Label(frame_controls, text="MANUAL OVERRIDE", font=("Courier", 12, "bold"), bg="#1A1A1A", fg="#FFFFFF").pack(pady=(0,5))

frame_arm = tk.Frame(frame_controls, bg="#1A1A1A")
frame_arm.pack()
tk.Button(frame_arm, text="GRAB", command=cmd_grab, width=6).grid(row=0, column=0, padx=2)
tk.Button(frame_arm, text="HALT ARM", command=cmd_stop_arm, width=8, fg="red").grid(row=0, column=1, padx=2)
tk.Button(frame_arm, text="RELEASE", command=cmd_rel, width=7).grid(row=0, column=2, padx=2)

frame_move = tk.Frame(frame_controls, bg="#1A1A1A")
frame_move.pack(pady=15)
tk.Button(frame_move, text="FWD", command=cmd_fwd, width=6).grid(row=0, column=1)
tk.Button(frame_move, text="LEFT", command=cmd_left, width=6).grid(row=1, column=0)
tk.Button(frame_move, text="STOP", command=cmd_stop, width=6, fg="red").grid(row=1, column=1)
tk.Button(frame_move, text="RIGHT", command=cmd_right, width=6).grid(row=1, column=2)
tk.Button(frame_move, text="BACK", command=cmd_back, width=6).grid(row=2, column=1)

root.after(100, update_gui)
root.mainloop()