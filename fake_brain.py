import asyncio
import random
from bleak import BleakClient, BleakScanner

# These are the exact UUIDs from your Arduino code!
UART_SERVICE_UUID = "6E400001-B5A3-F393-E0A9-E50E24DCCA9E"
RX_CHAR_UUID = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"

async def run_fake_brain():
    print("Scanning for OctaBot...")
    devices = await BleakScanner.discover()
    
    octabot_address = None
    for d in devices:
        if d.name == "OctaBot":
            octabot_address = d.address
            print(f"Found OctaBot at {octabot_address}!")
            break

    if not octabot_address:
        print("Could not find OctaBot. Is the Arduino turned on?")
        return

    print("Connecting to OctaBot...")
    async with BleakClient(octabot_address) as client:
        print("Connected! Starting EEG Simulation...")
        
        while True:
            # Simulate a brainwave attention score (0 to 100)
            attention_score = random.randint(40, 100)
            print(f"Current Attention Level: {attention_score}%")
            
            if attention_score > 80:
                print(">> High Focus! Sending MOVE FORWARD command (!B51)")
                # Send the exact byte array your Arduino expects: ! B 5 1
                await client.write_gatt_char(RX_CHAR_UUID, bytearray(b'!B51'))
            else:
                print(">> Low Focus. Sending STOP command (!B50)")
                # Send the exact byte array your Arduino expects: ! B 5 0
                await client.write_gatt_char(RX_CHAR_UUID, bytearray(b'!B50'))
            
            await asyncio.sleep(2) # Wait 2 seconds before the next "brainwave"

# Run the async loop
asyncio.run(run_fake_brain())