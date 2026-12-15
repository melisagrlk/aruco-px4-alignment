# PX4 ile ArUco Hizalama / ArUco Alignment with PX4

[Türkçe](#türkçe) · [English](#english) · [Komutlar / Commands](#komutlar--commands)

## Türkçe

Bu projede Gazebo’daki bir drone’u, aşağı bakan kamerasını kullanarak yerdeki
ArUco işaretçisinin üzerine hizaladım. Python ve OpenCV ile **ID 7** işaretçisini
bulup görüntü merkezinden kaç piksel uzakta olduğunu hesapladım. MAVSDK bu
farka göre PX4’e kısa yatay hız komutları gönderiyor.

Drone her hareketten sonra yeni bir kare alıyor. İşaretçi görüntü merkezine
15 piksel kadar yaklaşırsa hizalama bitiyor. İşaretçi görünmezse program
düzeltme yapmayı bırakıp Offboard modunu kapatıyor.

### Deneme sonuçları

- Tek düzeltmede görüntü merkezine uzaklık **64,4 pikselden 56,0 piksele** indi.
- Otomatik denemede uzaklık **59,6 pikselden 13,0 piksele** indi. Program
  20 düzeltmeden sonra 15 piksel eşiğine ulaşıp durdu.
- Hedef kaybı testinde ikinci kamera ölçümü yerine yapay olarak
  “işaretçi bulunamadı” sonucu verdim. Program hizalamayı durdurdu ve
  Offboard modunu kapattı.

Kalkış ve inişi PX4 terminalinden başlattım. Aradaki hizalamayı Python kodu yaptı.
Kurulum ve çalıştırma adımları aşağıdaki Komutlar bölümünde.

## English

In this project, I used a downward-facing camera to align a simulated
Gazebo drone above an ArUco marker. Python and OpenCV detect **marker ID 7**
and measure how far it is from the center of the image. MAVSDK uses that
offset to send short horizontal velocity commands to PX4.

The drone takes a new camera frame after each correction. Alignment finishes
when the marker is within 15 pixels of the image center. If the marker
disappears, the program stops making corrections and exits Offboard mode.

### Test results

- One correction reduced the distance from **64.4 px to 56.0 px**.
- Automatic alignment reduced the distance from **59.6 px to 13.0 px**.
  The program reached the 15 px threshold after 20 corrections.
- For the marker-loss test, I replaced the second camera measurement with
  a simulated “marker not found” result. The program stopped aligning and
  exited Offboard mode.

I started takeoff and landing from the PX4 terminal. The Python program
handled the alignment in between. Setup and run commands are below.

## Komutlar / Commands

Test ortamı / Tested with: WSL2 Ubuntu 22.04, Gazebo Sim 8.11.0,
Python 3.10, and a PX4 v1.17 development build.

### Kurulum / Setup

Önce `gz_x500_mono_cam_down` hedefini destekleyen bir PX4 SITL kurulumu gerekli.
A PX4 SITL installation that supports `gz_x500_mono_cam_down` is required.

Proje klasöründe / From the project directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### Terminal 1 — Simülasyon / Simulation

```bash
cd ~/PX4-Autopilot
HEADLESS=1 make px4_sitl gz_x500_mono_cam_down
```

### Terminal 2 — Levhayı ekle / Add the marker

Proje klasöründe, her yeni Gazebo oturumu için bir kez çalıştır.
Run once per Gazebo session from the project directory.

```bash
source .venv/bin/activate

gz service -s /world/default/create \
  --reqtype gz.msgs.EntityFactory \
  --reptype gz.msgs.Boolean \
  --timeout 5000 \
  --req "sdf_filename: \"$PWD/aruco_pad.sdf\""
```

### Terminal 3 — Yer istasyonu / Ground station

Proje klasöründe / From the project directory:

```bash
source .venv/bin/activate
python -u gcs_cli.py
```

Yer istasyonu bağlıyken Terminal 1’deki `pxh>` isteminde aşağıdaki komutları
sırayla gir. İlk komuttan sonra `Armed by internal command` mesajını bekle.
With the ground station connected, enter these commands at the `pxh>` prompt
in Terminal 1. Wait for `Armed by internal command` after the first command.

```text
commander arm
commander takeoff
```

`listener vehicle_local_position` komutuyla `z` değerini kontrol et.
`z` yaklaşık `-3.0 m` olduğunda Terminal 2’de hizalamayı başlat.
Check `z` with `listener vehicle_local_position`. When it is close to
`-3.0 m`, start alignment in Terminal 2.

```bash
python -u aruco_align.py
```

Program bitince Terminal 1’den iniş yap.
When the program finishes, land from Terminal 1.

```text
commander land
```

## Dosyalar / Files

- `aruco_align.py` — Kamera işleme ve hizalama / Camera processing and alignment
- `aruco_pad.sdf` — Gazebo’daki ArUco levhası / ArUco marker model
- `gcs_cli.py` — Yer istasyonu komut satırı / Ground station CLI
- `mission_takeoff.py`, `mission_waypoints.py` — Uçuş örnekleri / Flight examples
- `requirements.txt` — Python paketleri / Python dependencies
