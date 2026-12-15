import asyncio
import sys
from mavsdk import System
from mavsdk.mission import MissionItem, MissionPlan

waypoint_list = []
geofence_list = []

async def run():
    drone = System()
    await drone.connect(system_address="udpin://0.0.0.0:14550")

    print("Baglanti kuruluyor...")
    async for state in drone.core.connection_state():
        if state.is_connected:
            print("MAVLink baglantisi basarili.")
            break

    print("CLI baslatildi.")
    print("\nKOMUTLAR:")
    print("  arm                          : Motorları aktif eder.")
    print("  disarm                       : Motorları durdurur.")
    print("  takeoff [irtifa]             : Belirtilen irtifaya kalkış yapar.")
    print("  land                         : Olduğu yere iniş yapar.")
    print("  mode [rtl/hold]              : Uçuş modunu değiştirir.")
    print("  waypoint add [en] [boy] [alt] [hiz] : Listeye yol noktası ekler.")
    print("  waypoint show                : Eklenen tüm waypointleri listeler.")
    print("  waypoint delete [sira_no]    : Belirtilen sıradaki waypointi siler.")
    print("  waypoint update [sira_no] [alt] : Belirtilen noktanın irtifasını günceller.")
    print("  waypoint clear               : Waypoint listesini temizler.")
    print("  waypoint upload              : Listeyi drona yükler ve görevi başlatır.")
    print("  geofence add [en] [boy] [r]  : Belleğe dairesel güvenlik sınırı ekler.")
    print("  geofence show                : Kayıtlı geofence sınırlarını listeler.")
    print("  geofence clear               : Geofence listesini temizler.")
    print("  exit                         : Terminalden çıkış yapar.\n")

    while True:
        loop = asyncio.get_event_loop()
        command = await loop.run_in_executor(None, input, "gcs > ")
        command = command.strip().lower()

        if command == "exit":
            print("Terminal kapatiliyor.")
            break

        elif command == "arm":
            print("Motorlar calistiriliyor...")
            await drone.action.arm()
            print("Arm islemi tamam.")

        elif command == "disarm":
            print("Motorlar durduruluyor...")
            await drone.action.disarm()
            print("Motorlar durduruldu.")

        elif command.startswith("takeoff"):
            parcalar = command.split()
            if len(parcalar) > 1:
                irtifa = float(parcalar[1])
            else:
                irtifa = 10.0
            
            print(f"IHA {irtifa} metreye kaldiriliyor...")
            await drone.action.set_takeoff_altitude(irtifa)
            await drone.action.takeoff()

        elif command == "land":
            print("Otonom inis baslatiliyor...")
            await drone.action.land()

        elif command.startswith("mode"):
            parcalar = command.split()
            if len(parcalar) > 1:
                hedef_mod = parcalar[1]
                if hedef_mod == "rtl":
                    print("RTL moduna geciliyor. Eve donus baslatildi.")
                    await drone.action.return_to_launch()
                elif hedef_mod == "hold":
                    print("HOLD moduna geciliyor. Drone havada sabitleniyor.")
                    await drone.action.hold()
                else:
                    print("Bilinmeyen mod. rtl veya hold kullanin.")
            else:
                print("Eksik parametre. Kullanim: mode [rtl/hold]")

        elif command.startswith("waypoint add"):
            parcalar = command.split()
            if len(parcalar) == 6:
                lat = float(parcalar[2])
                lon = float(parcalar[3])
                alt = float(parcalar[4])
                hiz = float(parcalar[5])

                wp = MissionItem(
                    lat, lon, alt, hiz, True, float('nan'), float('nan'),
                    MissionItem.CameraAction.NONE, float('nan'), float('nan'),
                    float('nan'), float('nan'), float('nan'),
                    MissionItem.VehicleAction.NONE
                )
                waypoint_list.append(wp)
                print(f"Waypoint eklendi. Toplam nokta: {len(waypoint_list)}")
            else:
                print("Eksik parametre. Kullanim: waypoint add [enlem] [boylam] [irtifa] [hiz]")

        # --- DOĞRULANAN KISIM: speed_m_s OLARAK DÜZELTİLDİ ---
        elif command == "waypoint show":
            if len(waypoint_list) == 0:
                print("Waypoint listesi bos.")
            else:
                print(f"Mevcut Waypoint Listesi ({len(waypoint_list)} Nokta):")
                for i, wp in enumerate(waypoint_list, 1):
                    print(f"  [{i}] Enlem: {wp.latitude_deg}, Boylam: {wp.longitude_deg}, Irtifa: {wp.relative_altitude_m}m, Hiz: {wp.speed_m_s}m/s")

        elif command.startswith("waypoint delete"):
            parcalar = command.split()
            if len(parcalar) > 2:
                indeks = int(parcalar[2]) - 1
                if 0 <= indeks < len(waypoint_list):
                    waypoint_list.pop(indeks)
                    print(f"{indeks + 1} siradaki waypoint silindi.")
                else:
                    print("Gecersiz sira numarasi.")
            else:
                print("Kullanim: waypoint delete [sira_no]")

        # --- DOĞRULANAN KISIM: speed_m_s OLARAK DÜZELTİLDİ ---
        elif command.startswith("waypoint update"):
            parcalar = command.split()
            if len(parcalar) == 4:
                indeks = int(parcalar[2]) - 1
                yeni_alt = float(parcalar[3])
                if 0 <= indeks < len(waypoint_list):
                    eski_wp = waypoint_list[indeks]
                    waypoint_list[indeks] = MissionItem(
                        eski_wp.latitude_deg, eski_wp.longitude_deg, yeni_alt, eski_wp.speed_m_s,
                        eski_wp.is_fly_through, eski_wp.gimbal_pitch_deg, eski_wp.gimbal_yaw_deg,
                        eski_wp.camera_action, eski_wp.loiter_time_s, eski_wp.camera_photo_interval_s,
                        eski_wp.acceptance_radius_m, eski_wp.yaw_deg, eski_wp.camera_photo_distance_m, eski_wp.vehicle_action
                    )
                    print(f"{indeks + 1} siradaki noktanin irtifasi {yeni_alt}m olarak guncellendi.")
                else:
                    print("Gecersiz sira numarasi.")
            else:
                print("Kullanim: waypoint update [sira_no] [yeni_irtifa]")

        elif command == "waypoint clear":
            waypoint_list.clear()
            print("Waypoint listesi temizlendi.")

        elif command == "waypoint upload":
            if len(waypoint_list) == 0:
                print("Liste bos. Once waypoint add ile nokta ekleyin.")
            else:
                print(f"{len(waypoint_list)} adet nokta yukleniyor ve gorev basliyor...")
                plan = MissionPlan(waypoint_list)
                await drone.mission.upload_mission(plan)
                await drone.mission.start_mission()
                waypoint_list.clear() 

        elif command.startswith("geofence add"):
            parcalar = command.split()
            if len(parcalar) == 5:
                lat = float(parcalar[2])
                lon = float(parcalar[3])
                radius = float(parcalar[4])
                geofence_list.append({"lat": lat, "lon": lon, "radius": radius})
                print(f"Geofence siniri bellege eklendi. Toplam sinir noktasi: {len(geofence_list)}")
            else:
                print("Kullanim: geofence add [enlem] [boylam] [yaricap]")

        elif command == "geofence show":
            if len(geofence_list) == 0:
                print("Kayitli geofence siniri bulunmuyor.")
            else:
                print("Aktif Geofence Sinirlari:")
                for i, gf in enumerate(geofence_list, 1):
                    print(f"  [{i}] Merkez Enlem: {gf['lat']}, Boylam: {gf['lon']}, Yaricap: {gf['radius']}m")

        elif command == "geofence clear":
            geofence_list.clear()
            print("Geofence listesi temizlendi.")

        else:
            print("Gecersiz veya bilinmeyen komut!")

if __name__ == "__main__":
    asyncio.run(run())