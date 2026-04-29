#                            Neuro Octa-Bot 🧠🐙
**An Asynchronous, Threat-Safe Brain-Computer Interface for Soft Assistive Robotics.**

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![Arduino](https://img.shields.io/badge/Arduino-C++-00979D.svg)
![Bluetooth](https://img.shields.io/badge/BLE-Sub--100ms-0082FC.svg)
![Status](https://img.shields.io/badge/Status-Prototype_Complete-brightgreen.svg)

## 🚀 The Vision
Traditional assistive robotics suffer from a critical flaw: they assume the user has the physical dexterity to operate a joystick, and they utilize rigid metal arms that present a blunt-force hazard. 

The **Neuro Octa-Bot** was engineered to completely rethink accessibility. By bridging raw EEG brainwaves with soft-robotic kinematics, this system allows individuals with severe neuromuscular impairments to physically interact with their environment using only cognitive focus. It prioritizes inherent mechanical compliance, absolute electrical stability, and a "Human-in-the-Loop" asynchronous software architecture.

## 📸 Image

<img width="418" height="575" alt="image" src="https://github.com/user-attachments/assets/3ffd595a-4a0a-4b6f-a339-0558a8e4d363" />


## ✨ Key Features
* **Cognitive Telemetry:** Translates raw EEG attention metrics (via NeuroSky) into discrete robotic actuation states.
* **Soft-Robotic Compliance:** Utilizes a custom 3D-printed, tendon-driven manipulator that organically curls around objects, completely eliminating the blunt-force risks of rigid metal arms.
* **Threat-Safe Asynchronous UI:** A custom macOS Command Center runs concurrent background threads, allowing caregivers to instantly halt the robot in `< 100ms` without freezing the BCI interface or dropping the Bluetooth link.
* **Split-Load Power Matrix:** Physically isolates the Arduino logic board from the 7.4V heavy-current motor matrix, permanently eradicating Under-Voltage Lockout (UVLO) system crashes.
* **Omnidirectional Kinematics:** 4-Wheel Mecanum drive system for lateral strafing in tight indoor environments.

## 🛠️ Hardware Stack
* **Neurology:** NeuroSky MindWave Mobile 2 (Dry-Sensor EEG)
* **Master Controller:** macOS (Python 3.10+)
* **Peripheral Logic:** Arduino Uno R4 Minima
* **Power Matrix:** 7.4V Witty Fox Li-Ion (Isolated) + 5V Logic Bank
* **Actuation:** Dual DRV8833 Motor Drivers, 4x TT DC Motors, 1x 360° Continuous Rotation Servo

## 💻 Software Architecture
This project abandons standard synchronous `delay()` loops. The Python UI utilizes `asyncio`, `bleak` (for BLE), and `threading` to simultaneously process incoming RFCOMM brainwaves, update the GUI telemetry, and listen for caregiver emergency overrides. The C++ firmware executes sub-100ms kinematic mappings via localized hardware PWM.

## ⚙️ Getting Started (macOS)

**1. Clone the Repository**
```bash
git clone [https://github.com/SteveTM-git/Neuro-Octabot.git](https://github.com/SteveTM-git/Neuro-Octabot.git)
cd Neuro-Octabot
