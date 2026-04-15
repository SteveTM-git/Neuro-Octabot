import asyncio
from bleak import BleakScanner

async def run_scanner():
    print("Starting deep 10-second radar scan... Please wait.")
    
    # Scanning for 10 full seconds
    devices = await BleakScanner.discover(timeout=10.0)
    
    print(f"\n--- SCAN COMPLETE: Found {len(devices)} devices ---")
    for d in devices:
        print(f"Name: {d.name} | Address: {d.address}")

asyncio.run(run_scanner())
