import ast
import asyncio
import re
import subprocess

import cv2
import numpy as np
from mavsdk import System
from mavsdk.offboard import VelocityNedYaw

CAMERA_TOPIC = (
    "/world/default/model/x500_mono_cam_down_0/"
    "link/camera_link/sensor/camera/image"
)
PIXELS_PER_METER = np.array([[-19.0, -223.0], [-240.0, -3.5]])
CENTER_RADIUS_PX = 15.0
MAX_SPEED_M_S = 0.20
MAX_CORRECTIONS = 25

dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
detector = cv2.aruco.ArucoDetector(dictionary)


def read_error():
    message = subprocess.check_output(
        ["gz", "topic", "-e", "-n", "1", "-t", CAMERA_TOPIC],
        text=True,
        timeout=15,
    )

    def field(name):
        match = re.search(rf"^{name}:[ \t]*(.+)$", message, re.MULTILINE)
        if match is None:
            raise ValueError(f"Kamera mesajında {name} alanı yok.")
        return match.group(1)

    width = int(field("width"))
    height = int(field("height"))
    stride = int(field("step"))
    pixel_format = field("pixel_format_type")
    pixels = np.frombuffer(ast.literal_eval("b" + field("data")), dtype=np.uint8)
    rows = pixels.reshape(height, stride)

    if pixel_format == "RGB_INT8":
        rgb = rows[:, :width * 3].reshape(height, width, 3)
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    elif pixel_format == "L_INT8":
        gray = rows[:, :width]
    else:
        raise ValueError(f"Beklenmeyen piksel biçimi: {pixel_format}")

    corners, ids, _ = detector.detectMarkers(gray)
    marker_ids = [] if ids is None else ids.ravel().tolist()
    if 7 not in marker_ids:
        return None

    center = corners[marker_ids.index(7)].reshape(4, 2).mean(axis=0)
    return center - np.array([width / 2, height / 2])


async def wait_connected(drone):
    async for state in drone.core.connection_state():
        if state.is_connected:
            return


async def align():
    drone = System(port=50052)
    await asyncio.wait_for(
        drone.connect(system_address="udpin://0.0.0.0:14540"), timeout=10
    )
    await asyncio.wait_for(wait_connected(drone), timeout=10)

    position = await asyncio.wait_for(anext(drone.telemetry.position()), timeout=5)
    altitude = position.relative_altitude_m
    if not 2.5 <= altitude <= 3.5:
        print(f"Hizalama başlatılmadı. Göreli irtifa: {altitude:.2f} m")
        return

    attitude = await asyncio.wait_for(
        anext(drone.telemetry.attitude_euler()), timeout=5
    )
    yaw = attitude.yaw_deg
    zero = VelocityNedYaw(0.0, 0.0, 0.0, yaw)
    offboard_started = False

    async def set_velocity(command):
        await asyncio.wait_for(drone.offboard.set_velocity_ned(command), timeout=3)

    try:
        for correction in range(MAX_CORRECTIONS + 1):
            try:
                error = await asyncio.to_thread(read_error)
            except subprocess.TimeoutExpired:
                print("Kamera zaman aşımı. Hizalama durduruldu.")
                return

            if error is None:
                print("ArUco 7 kayıp. Hizalama durduruldu.")
                return

            distance = np.linalg.norm(error)
            print(
                f"Ölçüm {correction + 1}: dx={error[0]:+.1f}, "
                f"dy={error[1]:+.1f}, toplam={distance:.1f} px"
            )

            if distance <= CENTER_RADIUS_PX:
                print("İşaretçi merkez eşiğinde. Hizalama tamamlandı.")
                return

            if correction == MAX_CORRECTIONS:
                print("Düzeltme sınırına ulaşıldı.")
                return

            if not offboard_started:
                await set_velocity(zero)
                await asyncio.sleep(1.5)
                await asyncio.wait_for(drone.offboard.start(), timeout=5)
                offboard_started = True

            east, north = np.linalg.solve(PIXELS_PER_METER, error)
            velocity = 0.5 * np.array([north, east])
            speed = np.linalg.norm(velocity)
            if speed > MAX_SPEED_M_S:
                velocity *= MAX_SPEED_M_S / speed

            north_speed, east_speed = map(float, velocity)
            await set_velocity(VelocityNedYaw(north_speed, east_speed, 0.0, yaw))
            await asyncio.sleep(2)
            await set_velocity(zero)
            await asyncio.sleep(1)
    finally:
        if offboard_started:
            try:
                await set_velocity(zero)
            finally:
                await asyncio.wait_for(drone.offboard.stop(), timeout=3)
                print("Offboard kapatıldı.")


if __name__ == "__main__":
    asyncio.run(align())
