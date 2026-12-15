import asyncio
from mavsdk import System

async def run():
    # 1. Drona Bağlan
    drone = System()
    await drone.connect(system_address="udpin://0.0.0.0:14550")

    print("Drone bekleniyor...")
    async for state in drone.core.connection_state():
        if state.is_connected:
            print("Bağlantı Başarılı!")
            break

    # 2. Global Konumun Alınmasını Bekle (GPS Fix)
    # Drone nerede olduğunu bilmeden havalanmaz
    print("GPS bekleniyor...")
    async for health in drone.telemetry.health():
        if health.is_global_position_ok and health.is_home_position_ok:
            print("GPS Fix tamam!")
            break

    # 3. Arm Etme (Motorları Çalıştırma)
    print("-- Arming")
    await drone.action.arm()

    # 4. Kalkış Emri (Takeoff)
    print("-- Takeoff")
    await drone.action.takeoff()

    # 5 saniye bekle ve sonra görevi bitir
    await asyncio.sleep(5)

if __name__ == "__main__":
    asyncio.run(run())