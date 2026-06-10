# 🏍️ Adaptive Motorcycle Balance Simulator

What happens if a motorcycle could actively fight gravity?

This project is a real-time motorcycle stabilization simulator that combines custom physics, control theory, and interactive visualization to explore how a bike can keep itself upright using steering and movable counterweights.

The simulator features a high-performance C physics engine, a Python/PyQt visualization layer, and an adaptive controller that continuously analyzes the bike's state and decides how to recover from disturbances before it falls.

---

## 🚀 Features

### Physics Engine
- Custom physics engine written in C for high-speed simulation
- Real-time lean angle dynamics
- Gravity-induced tipping behavior
- Counterweight-based stabilization
- Counter-steering stabilization
- Tire traction limits
- Damping and inertial effects
- Runtime parameter modification without restarting simulation

### Interactive Simulation
- Real-time motorcycle visualization
- Drag-and-release "kick" system to disturb the bike
- Live torque vector rendering
- Scrolling telemetry graphs
- Adjustable velocity, weight, and controller gains
- Slow-motion mode for analysis
- Pause and resume support

### Adaptive Control System
The onboard controller doesn't simply follow hardcoded rules.

It continuously:

1. Observes the bike's behavior
2. Estimates physical parameters during runtime
3. Calculates the torque required for recovery
4. Decides how much correction should come from:
   - Steering
   - Counterweight shifting
   - Or both simultaneously

This allows the system to adapt its stabilization strategy as conditions change.

---

## 🧠 How the Controller Works

The motorcycle has two available actuators:

### Steering Control
Turns the front wheel to generate stabilizing torque.

### Counterweight Control
Moves an internal mass laterally to shift the center of gravity.

The controller evaluates the current state of the bike and dynamically allocates corrective effort between these two systems.

Rather than asking:

> "How do I keep the bike upright?"

it asks:

> "Which actuator should do the work right now?"

This creates a control-allocation problem similar to those found in robotics, aerospace systems, and autonomous vehicles.

---

## 📊 Visualized Data

The simulator provides live visualization of:

- Lean angle
- Lean velocity
- Counterweight position
- Gravity torque
- Weight-shift torque
- Steering torque
- Net system torque

This makes it possible to observe exactly why the motorcycle remains stable—or why it fails.

---

## 🎮 Controls

| Control | Purpose |
|----------|----------|
| Drag & Release | Apply a disturbance ("kick") |
| Velocity Slider | Adjust forward speed |
| Weight Slider | Adjust counterweight mass |
| Shift Gain | Tune counterweight response |
| Steering Gain | Tune steering response |
| AI Toggle | Enable adaptive controller |
| Slow Motion | Analyze behavior frame-by-frame |
| Reset | Return bike to upright position |

---

## 🛠️ Tech Stack

### Physics Layer
- C
- Python C Extensions

### Visualization Layer
- Python
- PyQt6
- PyQtGraph
- NumPy

### Concepts Used
- Rigid body dynamics
- Feedback control
- Control allocation
- Online parameter estimation
- Real-time simulation
- Vehicle stabilization

---

## 🎯 Why I Built This

I wanted to explore how a balancing vehicle could intelligently decide between multiple stabilization methods instead of relying on a single control mechanism.

The project started as a motorcycle balancing experiment and gradually evolved into a control-system sandbox where I could test ideas involving:

- Autonomous stabilization
- Dynamic actuator allocation
- System identification
- Vehicle control theory

---

## Future Ideas

- Kalman filtering
- Full bicycle model dynamics
- Reinforcement learning controller
- Terrain disturbances
- Sensor noise simulation
- Path following
- Autonomous cornering
- Multi-body suspension model

---

> "A motorcycle stays upright because physics allows it.
> A self-balancing motorcycle stays upright because physics and control theory agree."
