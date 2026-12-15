import asyncio
from mavsdk import System
from mavsdk.mission import (MissionItem, MissionPlan)

async def run():
    drone = System()
    # Senin sisteminde çalışan portu (14590) kullanıyoruz
    await drone.connect(system_address="udpin://0.0.0.0:14550")


    print("Drone bekleniyor...")
    async for state in drone.core.connection_state():
        if state.is_connected:
            print("Bağlantı Başarılı!")
            break

    # 1. Görev Listesini Oluşturma
    mission_items = []
    
    # Waypoint 1
    mission_items.append(MissionItem(
        47.398039859999997, 8.5455725400000002,
        10.0, 5.0, True, float('nan'), float('nan'),
        MissionItem.CameraAction.NONE, float('nan'), float('nan'),
        float('nan'), float('nan'), float('nan'),
        MissionItem.VehicleAction.NONE  # İşte eksik olan parametre buydu!
    ))

    # Waypoint 2
    mission_items.append(MissionItem(
        47.398036222222222, 8.5450146444444444,
        15.0, 3.0, True, float('nan'), float('nan'),
        MissionItem.CameraAction.NONE, float('nan'), float('nan'),
        float('nan'), float('nan'), float('nan'),
        MissionItem.VehicleAction.NONE
    ))

    # Waypoint 3
    mission_items.append(MissionItem(
        47.3978256, 8.5450092,
        10.0, 5.0, True, float('nan'), float('nan'),
        MissionItem.CameraAction.NONE, float('nan'), float('nan'),
        float('nan'), float('nan'), float('nan'),
        MissionItem.VehicleAction.NONE
    ))

    mission_plan = MissionPlan(mission_items)

    # 2. Görevi Yükleme (Upload)
    print("-- Görev yükleniyor...")
    await drone.mission.set_return_to_launch_after_mission(True)
    await drone.mission.upload_mission(mission_plan)
    print("Görev başarıyla yüklendi.")

    # 3. Kalkış ve Görev Başlatma
    print("-- Arming")
    await drone.action.arm()

    print("-- Görev başlatılıyor...")
    await drone.mission.start_mission()

    # 4. Durum Takibi ve Ara Müdahale
    async for mission_progress in drone.mission.mission_progress():
        print(f"Görev Durumu: {mission_progress.current}/{mission_progress.total}")
        
        # 2. Waypoint'e ulaşıldığında duraklatma (Senaryo gereği)
        if mission_progress.current == 2:
            print("!!! 2. Waypoint'e ulaşıldı. Görev 5 saniye duraklatılıyor...")
            await drone.mission.pause_mission()
            await asyncio.sleep(5)
            print(">>> Görev devam ettiriliyor...")
            await drone.mission.start_mission()
            
        if mission_progress.current == mission_progress.total:
            print("Görev tamamlandı!")
            break

if __name__ == "__main__":
    asyncio.run(run())