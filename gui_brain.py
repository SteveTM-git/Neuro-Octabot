import tkinter as tk
import asyncio
import threading
import random
import queue
from bleak import BleakClient, BleakScanner

# --- BLE UUIDs ---
UART_SERVICE_UUID = "6E400001-B5A3-F393-E0A9-E50E24DCCA9E"
RX_CHAR_UUID = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"

# --- Global Shared Data ---
command_queue = queue.Queue()
status = {"connected": False, "attention": 0, "auto": False, "msg": "Scanning..."}

# --- Async BLE Background Task ---
async def ble_loop():
    while True:
        status["msg"] = "Scanning for OctaBot..."
        status["connected"] = False
        devices = await BleakScanner.discover(timeout=3.0)
        target = next((d for d in devices if d.name == "Arduino"), None)

        if target:
            try:
                status["msg"] = f"Found! Connecting..."
                async with BleakClient(target) as client:
                    status["connected"] = True
                    status["msg"] = "CONNECTED TO ROBOT"
                    print("Connected to OctaBot!")

                    while client.is_connected:
                        # 1. Process any manual button clicks from the GUI
                        while not command_queue.empty():
                            cmd = command_queue.get()
                            # Added response=False to prevent Mac stalling!
                            await client.write_gatt_char(RX_CHAR_UUID, cmd, response=False)

                        # 2. Process Auto-EEG Brainwave Simulation
                        if status["auto"]:
                            att = random.randint(40, 100)
                            status["attention"] = att
                            
                            if att >= 80:
                                # High Focus -> Send GRAB command (!B11)
                                await client.write_gatt_char(RX_CHAR_UUID, b'!B11', response=False)
                            else:
                                # Low Focus -> Send RELEASE command (!B21)
                                await client.write_gatt_char(RX_CHAR_UUID, b'!B21', response=False)
                            
                            await asyncio.sleep(1.0) # Wait 1 second between "brainwaves"
                        else:
                            status["attention"] = 0
                            await asyncio.sleep(0.1) # Fast loop when waiting for manual clicks
            except Exception as e:
                status["msg"] = f"Error: Lost Connection"
                status["connected"] = False
                await asyncio.sleep(2.0)
        else:
            await asyncio.sleep(2.0)

# --- Start the Bluetooth loop in a background thread ---
def start_background_loop(loop):
    asyncio.set_event_loop(loop)
    loop.run_until_complete(ble_loop())

worker_loop = asyncio.new_event_loop()
threading.Thread(target=start_background_loop, args=(worker_loop,), daemon=True).start()

# --- MacOS GUI (Tkinter) ---
def send_grab():
    command_queue.put(b'!B11')

def send_release():
    command_queue.put(b'!B21')

def toggle_auto():
    status["auto"] = not status["auto"]
    if status["auto"]:
        btn_auto.config(text="STOP Auto-EEG", highlightbackground="#ff4d4d")
    else:
        btn_auto.config(text="START Auto-EEG Simulation", highlightbackground="#4CAF50")
        command_queue.put(b'!B21')

def update_gui():
    # Update Connection Status Text
    lbl_status.config(text=f"Status: {status['msg']}")
    if status["connected"]:
        lbl_status.config(fg="green")
    else:
        lbl_status.config(fg="red")

    # Update Brainwave UI Numbers
    if status["auto"]:
        att = status["attention"]
        lbl_att.config(text=f"Attention: {att}%")
        if att >= 80:
            lbl_att.config(fg="blue")
        else:
            lbl_att.config(fg="black")
    else:
        lbl_att.config(text="Attention: --%", fg="gray")

    # Loop this GUI update every 100ms
    root.after(100, update_gui)

# --- Setup the Window ---
root = tk.Tk()
root.title("Neuro Octa-Bot Dashboard")
root.geometry("400x380")
root.configure(bg="#f0f0f0")

# UI Layout
lbl_title = tk.Label(root, text="BCI Control Interface", font=("Arial", 20, "bold"), bg="#f0f0f0")
lbl_title.pack(pady=10)

lbl_status = tk.Label(root, text="Status: Starting...", font=("Arial", 12, "bold"), bg="#f0f0f0")
lbl_status.pack()

# Manual Controls Frame
frame_manual = tk.LabelFrame(root, text="Manual Controls", bg="#f0f0f0", padx=10, pady=10)
frame_manual.pack(pady=15, fill="x", padx=20)

btn_grab = tk.Button(frame_manual, text="GRAB (Curl Tentacle)", command=send_grab, width=25)
btn_grab.pack(pady=5)

btn_rel = tk.Button(frame_manual, text="RELEASE (Uncurl Tentacle)", command=send_release, width=25)
btn_rel.pack(pady=5)

# Auto Simulation Frame
frame_auto = tk.LabelFrame(root, text="Brainwave Simulation", bg="#f0f0f0", padx=10, pady=10)
frame_auto.pack(pady=10, fill="x", padx=20)

lbl_att = tk.Label(frame_auto, text="Attention: --%", font=("Arial", 24, "bold"), bg="#f0f0f0")
lbl_att.pack(pady=5)

btn_auto = tk.Button(frame_auto, text="START Auto-EEG Simulation", command=toggle_auto)
btn_auto.pack(pady=5)

# Start GUI loop
root.after(100, update_gui)
root.mainloop()
