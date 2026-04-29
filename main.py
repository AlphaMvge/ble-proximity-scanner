import asyncio
import argparse
import math
from bleak import BleakScanner
from rich.console import Console
from rich.table import Table
from rich.live import Live
from rich.panel import Panel

# Default Configuration
DEFAULT_TX_POWER = -59  # RSSI at 1 meter
DEFAULT_N = 2.5        # Path loss exponent

console = Console()

def calculate_distance(rssi, tx_power, n):
    """Estimate distance in meters using Log-Distance Path Loss model."""
    if rssi == 0:
        return float('inf')
    # Formula: d = 10 ^ ((TxPower - RSSI) / (10 * n))
    return round(10 ** ((tx_power - rssi) / (10 * n)), 2)

async def main(tx_power, n):
    devices_data = {}

    def detection_callback(device, advertisement_data):
        rssi = advertisement_data.rssi
        dist = calculate_distance(rssi, tx_power, n)
        if device.address not in devices_data:
            console.print(f"[green]New Device Found:[/green] {device.address} ({device.name or 'Unknown'})")
        devices_data[device.address] = {
            "name": device.name or "[dim]Unknown[/dim]",
            "rssi": rssi,
            "dist": dist,
            "seen": True
        }

    scanner = BleakScanner(detection_callback)
    
    header = Panel.fit(
        "[bold blue]BLE Proximity Scanner[/bold blue]\n[dim]Scanning for active devices...[/dim]",
        border_style="blue"
    )
    console.print(header)

    await scanner.start()
    
    try:
        with Live(console=console, refresh_per_second=4) as live:
            while True:
                table = Table(
                    title="Detected Devices", 
                    border_style="blue", 
                    expand=True,
                    show_header=True,
                    header_style="bold cyan"
                )
                table.add_column("MAC Address", style="white", no_wrap=True)
                table.add_column("Name", style="magenta")
                table.add_column("RSSI (dBm)", justify="right")
                table.add_column("Est. Range", justify="right")

                # Sort by distance (closest first)
                sorted_devices = sorted(devices_data.items(), key=lambda x: x[1]['dist'])

                for addr, info in sorted_devices:
                    color = "green" if info['dist'] < 2 else "yellow" if info['dist'] < 10 else "red"
                    range_text = f"[{color}]{info['dist']}m[/{color}]"
                    
                    table.add_row(
                        addr, 
                        info['name'], 
                        str(info['rssi']), 
                        range_text
                    )
                
                live.update(table)
                await asyncio.sleep(0.5)
    except KeyboardInterrupt:
        await scanner.stop()
        console.print("\n[bold red]Stopping Scanner...[/bold red]")
    except Exception as e:
        console.print(f"\n[bold red]Error:[/bold red] {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="BLE Proximity Scanner")
    parser.add_argument("--tx-power", type=int, default=DEFAULT_TX_POWER, help="RSSI at 1 meter")
    parser.add_argument("--n", type=float, default=DEFAULT_N, help="Path loss exponent")
    args = parser.parse_args()

    try:
        asyncio.run(main(args.tx_power, args.n))
    except KeyboardInterrupt:
        pass
