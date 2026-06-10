import sys
import math
import numpy as np

from PyQt6 import QtWidgets, QtCore, QtGui
import pyqtgraph as pg

import moto_physics

pg.setConfigOptions(antialias=True)
pg.setConfigOption('background', '#121212')
pg.setConfigOption('foreground', '#d4d4d4')

class FloatSlider(QtWidgets.QWidget):
    """Custom Qt Widget for Float Sliders"""
    def __init__(self, label, min_val, max_val, default_val, callback):
        super().__init__()
        self.min_val = min_val
        self.max_val = max_val
        self.callback = callback
        self.current_val = default_val
        
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        
        self.label_widget = QtWidgets.QLabel(f"{label}: {default_val:+.1f}" if min_val < 0 else f"{label}: {default_val:.1f}")
        self.label_widget.setFont(QtGui.QFont("Segoe UI", 10, QtGui.QFont.Weight.Bold))
        layout.addWidget(self.label_widget)
        
        self.slider = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.slider.setMinimum(0)
        self.slider.setMaximum(1000)
        
        start_ratio = (default_val - min_val) / (max_val - min_val)
        self.slider.setValue(int(start_ratio * 1000))
        self.slider.valueChanged.connect(self._on_change)
        
        layout.addWidget(self.slider)

    def _on_change(self, int_val):
        ratio = int_val / 1000.0
        val = self.min_val + ratio * (self.max_val - self.min_val)
        self.current_val = val
        self._update_label(val)
        self.callback(val)

    def _update_label(self, val):
        if self.min_val < 0:
            self.label_widget.setText(f"{self.label_widget.text().split(':')[0]}: {val:+.1f}")
        else:
            self.label_widget.setText(f"{self.label_widget.text().split(':')[0]}: {val:.1f}")

    def set_value(self, val):
        val = max(self.min_val, min(self.max_val, val))
        self.current_val = val
        ratio = (val - self.min_val) / (self.max_val - self.min_val)
        
        self.slider.blockSignals(True)
        self.slider.setValue(int(ratio * 1000))
        self.slider.blockSignals(False)
        
        self._update_label(val)
        self.callback(val)

class IntSlider(QtWidgets.QWidget):
    """Custom Qt Widget for Discrete Weight Blocks (1kg increments)"""
    def __init__(self, label, min_val, max_val, default_val, callback):
        super().__init__()
        self.min_val = int(min_val)
        self.max_val = int(max_val)
        self.callback = callback
        self.current_val = int(default_val)
        
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        
        self.label_widget = QtWidgets.QLabel(f"{label}: {self.current_val} kg")
        self.label_widget.setFont(QtGui.QFont("Segoe UI", 10, QtGui.QFont.Weight.Bold))
        layout.addWidget(self.label_widget)
        
        self.slider = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.slider.setMinimum(self.min_val)
        self.slider.setMaximum(self.max_val)
        self.slider.setSingleStep(1)
        self.slider.setPageStep(5)
        self.slider.setValue(self.current_val)
        self.slider.valueChanged.connect(self._on_change)
        
        layout.addWidget(self.slider)

    def _on_change(self, int_val):
        self.current_val = int_val
        self._update_label(int_val)
        self.callback(float(int_val)) 

    def _update_label(self, val):
        base_label = self.label_widget.text().split(':')[0]
        self.label_widget.setText(f"{base_label}: {val} kg")

    def set_value(self, val):
        val = max(self.min_val, min(self.max_val, int(val)))
        self.current_val = val
        
        self.slider.blockSignals(True)
        self.slider.setValue(val)
        self.slider.blockSignals(False)
        
        self._update_label(val)
        self.callback(float(val))

class PhysicsVector:
    """A professional physics vector with a constant-width shaft and fixed-size head."""
    def __init__(self, plot_widget, color, width=3, head_size=14, z_value=5, style=QtCore.Qt.PenStyle.SolidLine):
        pen = pg.mkPen(color=color, width=width, style=style)
        self.shaft = plot_widget.plot([], [], pen=pen)
        self.shaft.setZValue(z_value)
        
        self.head = pg.ArrowItem(pen=color, brush=color, headLen=head_size, headWidth=head_size*0.8, tailLen=0)
        self.head.setZValue(z_value + 1)
        plot_widget.addItem(self.head)
        self.head.hide()

    def update(self, start_x, start_y, dx, dy):
        mag = math.hypot(dx, dy)
        if mag < 0.005:
            self.shaft.setData([], [])
            self.head.hide()
            return
            
        end_x = start_x + dx
        end_y = start_y + dy
        
        self.shaft.setData([start_x, end_x], [start_y, end_y])
        self.head.setPos(end_x, end_y)
        
        angle_deg = 180 - math.degrees(math.atan2(dy, dx))
        
        self.head.setStyle(angle=angle_deg)
        self.head.show()

class KickViewBox(pg.ViewBox):
    def __init__(self, app_ref, **kwargs):
        super().__init__(**kwargs)
        self.app_ref = app_ref
        self.setMouseEnabled(x=False, y=False) 

    def mouseDragEvent(self, ev, axis=None):
        if ev.button() == QtCore.Qt.MouseButton.LeftButton:
            if ev.isStart():
                pos = self.mapSceneToView(ev.buttonDownScenePos())
                self.app_ref.start_drag(pos.x(), pos.y())
                ev.accept()
            elif ev.isFinish():
                pos = self.mapSceneToView(ev.scenePos())
                self.app_ref.end_drag(pos.x(), pos.y())
                ev.accept()
            else:
                pos = self.mapSceneToView(ev.scenePos())
                self.app_ref.update_drag(pos.x(), pos.y())
                ev.accept()
        else:
            super().mouseDragEvent(ev, axis)

class MotoProApp(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("GPU-Accelerated Motorcycle Physics (MIMO AI Edition)")
        self.resize(1300, 850)
        
        self.sim = moto_physics.Sim()
        
        # State variables
        self.is_dragging = False
        self.drag_dx = 0.0
        self.drag_dy = 0.0
        self.drag_start_x = 0.0
        self.drag_start_y = 0.0

        self.is_paused = False
        self.is_slowmo = False

        # Physics variables
        self.current_phi = 0.0
        self.current_dphi = 0.0
        self.current_xm = 0.0
        self.current_delta = 0.0
        self.current_tg = 0.0
        self.current_tf = 0.0
        self.current_ts = 0.0
        self.current_tnet = 0.0
        self.current_ddphi = 0.0
        self.current_t = 0.0

        # System Identification Params (learned dynamically by AI)
        self.I_est = 150.0
        self.C_est = -9.81
        self.S_est = -500.0 # Estimated steering torque gain

        # AI Control variables
        self.auto_pilot_enabled = False
        self.ai_lock_m = False
        self.ai_center_m = False # State for locking counterweights at 0
        self.ai_lock_kpf = False
        self.ai_lock_kps = False

        self.hist_len = 200
        self.ptr = 0 
        
        self.t_data = np.zeros(self.hist_len)
        self.phi_data = np.zeros(self.hist_len)
        self.xm_data = np.zeros(self.hist_len)
        self.tg_data = np.zeros(self.hist_len)
        self.tf_data = np.zeros(self.hist_len)
        self.ts_data = np.zeros(self.hist_len)
        self.tnet_data = np.zeros(self.hist_len)

        self.setup_ui()
        
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.update_sim)
        self.timer.start(16)

    def setup_ui(self):
        main_widget = QtWidgets.QWidget()
        self.setCentralWidget(main_widget)
        layout = QtWidgets.QHBoxLayout(main_widget)
        
        splitter = QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal)
        layout.addWidget(splitter, stretch=3)
        
        # Left Side: Simulation View
        self.view_widget = pg.GraphicsLayoutWidget()
        splitter.addWidget(self.view_widget)
        
        self.vb = KickViewBox(self)
        self.plot_anim = self.view_widget.addPlot(title="Front Kinematic View (Drag to Kick!)", viewBox=self.vb)
        self.plot_anim.setAspectLocked(True)
        self.plot_anim.setXRange(-1.5, 1.5)
        self.plot_anim.setYRange(-0.2, 1.5)
        self.plot_anim.hideAxis('bottom')
        self.plot_anim.hideAxis('left')
        self.plot_anim.addLine(y=0, pen=pg.mkPen('#ffffff', width=3))
        
        self.bike_line = self.plot_anim.plot([], [], pen=pg.mkPen('#3498db', width=10))
        self.bike_line.setZValue(20)
        self.mass_dot = self.plot_anim.plot([], [], symbol='s', symbolSize=18, symbolBrush='#e74c3c', symbolPen='w') 
        self.mass_dot.setZValue(21)
        
        self.vec_tg = PhysicsVector(self.plot_anim, '#2ecc71', width=3)
        self.vec_tf = PhysicsVector(self.plot_anim, '#e74c3c', width=3)
        self.vec_ts = PhysicsVector(self.plot_anim, '#9b59b6', width=3)
        self.vec_tnet = PhysicsVector(self.plot_anim, '#f1c40f', width=5, head_size=18, z_value=15, style=QtCore.Qt.PenStyle.DashLine)
        
        self.vec_slingshot = PhysicsVector(self.plot_anim, '#ff9f43', width=7, head_size=25, z_value=30)
        
        self.dash_text = pg.TextItem("", color='#00ffcc', anchor=(0, 1))
        self.plot_anim.addItem(self.dash_text)
        self.dash_text.setPos(-1.4, 1.4)
        self.dash_text.setFont(QtGui.QFont("Consolas", 12))

        # AI Telemetry HUD Text
        self.ai_hud = pg.TextItem("", color='#2ecc71', anchor=(1, 1))
        self.plot_anim.addItem(self.ai_hud)
        self.ai_hud.setPos(1.4, 1.4)
        self.ai_hud.setFont(QtGui.QFont("Consolas", 12, QtGui.QFont.Weight.Bold))

        self.alert_text = pg.TextItem("", color='#ff0000', anchor=(0.5, 0.5))
        self.plot_anim.addItem(self.alert_text)
        self.alert_text.setPos(0, 0.7)
        self.alert_text.setFont(QtGui.QFont("Arial", 30, QtGui.QFont.Weight.Bold))

        # Right Side: Scrolling Graphs
        self.graph_widget = pg.GraphicsLayoutWidget()
        splitter.addWidget(self.graph_widget)
        
        self.plot_kin = self.graph_widget.addPlot(title="Kinematics (rad / m)")
        self.plot_kin.addLegend(offset=(10, 10))
        self.plot_kin.showGrid(x=True, y=True, alpha=0.3)
        self.plot_kin.setYRange(-1.6, 1.6)
        self.curve_phi = self.plot_kin.plot(pen=pg.mkPen('#3498db', width=2), name="Lean (phi)")
        self.curve_xm = self.plot_kin.plot(pen=pg.mkPen('#e74c3c', width=2), name="Mass Pos (xm)")
        
        self.graph_widget.nextRow()
        
        self.plot_trq = self.graph_widget.addPlot(title="Torques (Nm)")
        self.plot_trq.addLegend(offset=(10, 10))
        self.plot_trq.showGrid(x=True, y=True, alpha=0.3)
        self.plot_trq.setYRange(-1500, 1500)
        self.curve_tg = self.plot_trq.plot(pen=pg.mkPen('#2ecc71', width=2), name="Gravity")
        self.curve_tf = self.plot_trq.plot(pen=pg.mkPen('#e74c3c', width=2), name="Weight Shift") 
        self.curve_ts = self.plot_trq.plot(pen=pg.mkPen('#9b59b6', width=2), name="Steer")
        self.curve_tnet = self.plot_trq.plot(pen=pg.mkPen('#f1c40f', width=2, style=QtCore.Qt.PenStyle.DashLine), name="Net Torque")

        # -- Controls Panel --
        ctrl_panel = QtWidgets.QWidget()
        ctrl_panel.setFixedWidth(270)
        layout.addWidget(ctrl_panel)
        vbox = QtWidgets.QVBoxLayout(ctrl_panel)
        vbox.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        
        self.btn_ai = QtWidgets.QPushButton("🤖 MIMO AI: OFF")
        self.btn_ai.setStyleSheet("background-color: #c0392b; color: white; padding: 15px; font-weight: bold; font-size: 14px; border-radius: 5px;")
        self.btn_ai.setCheckable(True)
        self.btn_ai.clicked.connect(self.toggle_ai)
        vbox.addWidget(self.btn_ai)
        vbox.addSpacing(5)

        self.ai_overrides_group = QtWidgets.QGroupBox("AI Manual Overrides")
        self.ai_overrides_group.setStyleSheet("QGroupBox { color: #f39c12; font-weight: bold; }")
        ov_layout = QtWidgets.QVBoxLayout(self.ai_overrides_group)

        self.btn_lock_m = QtWidgets.QPushButton("🔓 Weights: AUTO")
        self.btn_lock_m.setCheckable(True)
        self.btn_lock_m.setStyleSheet("background-color: #34495e; color: white; padding: 5px; border-radius: 3px;")
        self.btn_lock_m.clicked.connect(self.toggle_lock_m)
        ov_layout.addWidget(self.btn_lock_m)

        # Center Counterweight Button
        self.btn_center_m = QtWidgets.QPushButton("🎯 Fix Weight at Center (0 kg)")
        self.btn_center_m.setCheckable(True)
        self.btn_center_m.setStyleSheet("background-color: #34495e; color: white; padding: 5px; border-radius: 3px;")
        self.btn_center_m.clicked.connect(self.toggle_center_m)
        ov_layout.addWidget(self.btn_center_m)

        self.btn_lock_kpf = QtWidgets.QPushButton("🔓 Shift Gain: AUTO")
        self.btn_lock_kpf.setCheckable(True)
        self.btn_lock_kpf.setStyleSheet("background-color: #34495e; color: white; padding: 5px; border-radius: 3px;")
        self.btn_lock_kpf.clicked.connect(self.toggle_lock_kpf)
        ov_layout.addWidget(self.btn_lock_kpf)

        self.btn_lock_kps = QtWidgets.QPushButton("🔓 Steer Gain: AUTO")
        self.btn_lock_kps.setCheckable(True)
        self.btn_lock_kps.setStyleSheet("background-color: #34495e; color: white; padding: 5px; border-radius: 3px;")
        self.btn_lock_kps.clicked.connect(self.toggle_lock_kps)
        ov_layout.addWidget(self.btn_lock_kps)

        vbox.addWidget(self.ai_overrides_group)
        vbox.addSpacing(10)

        playback_layout = QtWidgets.QHBoxLayout()
        self.btn_pause = QtWidgets.QPushButton("⏸ PAUSE")
        self.btn_pause.setCheckable(True)
        self.btn_pause.setStyleSheet("background-color: #e67e22; color: white; padding: 10px; font-weight: bold; border-radius: 5px;")
        self.btn_pause.clicked.connect(self.toggle_pause)
        
        self.btn_slowmo = QtWidgets.QPushButton("🐢 SLOW MO")
        self.btn_slowmo.setCheckable(True)
        self.btn_slowmo.setStyleSheet("background-color: #9b59b6; color: white; padding: 10px; font-weight: bold; border-radius: 5px;")
        self.btn_slowmo.clicked.connect(self.toggle_slowmo)
        
        playback_layout.addWidget(self.btn_pause)
        playback_layout.addWidget(self.btn_slowmo)
        vbox.addLayout(playback_layout)
        vbox.addSpacing(15)
        
        self.slider_v = FloatSlider("Velocity (v)", 0.0, 20.0, 2.0, lambda v: self.sim.set_param("v", v))
        self.slider_m = IntSlider("Weight Blocks", 0, 50, 15, lambda v: self.sim.set_param("m", v))
        self.slider_kpf = FloatSlider("Shift Gain (Kp)", 0.0, 100.0, 50.0, lambda v: self.sim.set_param("Kp_fluid", v))
        self.slider_kps = FloatSlider("Steer Gain (Ks)", 0.0, 5.0, 0.5, lambda v: self.sim.set_param("Kp_steer", v))
        
        vbox.addWidget(self.slider_v)
        vbox.addWidget(self.slider_m)
        vbox.addWidget(self.slider_kpf)
        vbox.addWidget(self.slider_kps)
        
        vbox.addSpacing(20)
        lbl_hint = QtWidgets.QLabel("🎯 SLINGSHOT:\nClick and pull anywhere on the\nleft view to kick the bike.")
        lbl_hint.setFont(QtGui.QFont("Segoe UI", 11, QtGui.QFont.Weight.Bold))
        lbl_hint.setStyleSheet("color: #ff9f43;")
        vbox.addWidget(lbl_hint)
        vbox.addSpacing(20)
        
        btn_reset = QtWidgets.QPushButton("RESET TO UPRIGHT")
        btn_reset.setStyleSheet("background-color: #2980b9; color: white; padding: 12px; font-weight: bold; font-size: 14px; border-radius: 5px;")
        btn_reset.clicked.connect(self.reset_simulation)
        vbox.addWidget(btn_reset)

    # --- Interaction Logic ---
    def toggle_ai(self, checked):
        self.auto_pilot_enabled = checked
        if checked:
            self.btn_ai.setText("🤖 MIMO AI: ON")
            self.btn_ai.setStyleSheet("background-color: #27ae60; color: white; padding: 15px; font-weight: bold; font-size: 14px; border-radius: 5px;")
        else:
            self.btn_ai.setText("🤖 MIMO AI: OFF")
            self.btn_ai.setStyleSheet("background-color: #c0392b; color: white; padding: 15px; font-weight: bold; font-size: 14px; border-radius: 5px;")
            self.ai_hud.setText("")

    def toggle_lock_m(self, checked):
        self.ai_lock_m = checked
        if checked:
            self.btn_lock_m.setText("🔒 Weights: LOCKED")
            self.btn_lock_m.setStyleSheet("background-color: #e67e22; color: white; padding: 5px; border-radius: 3px; font-weight: bold;")
        else:
            self.btn_lock_m.setText("🔓 Weights: AUTO")
            self.btn_lock_m.setStyleSheet("background-color: #34495e; color: white; padding: 5px; border-radius: 3px;")

    def toggle_center_m(self, checked):
        """Forces the counterweight to perfectly center (0) and grays out the slider."""
        self.ai_center_m = checked
        if checked:
            self.btn_center_m.setText("🎯 Weights: CENTERED & LOCKED")
            self.btn_center_m.setStyleSheet("background-color: #c0392b; color: white; padding: 5px; border-radius: 3px; font-weight: bold;")
            
            # Snap slider to 0, disable user interaction, and prevent standard lock button from interfering
            self.slider_m.set_value(0)
            self.slider_m.setEnabled(False)
            self.btn_lock_m.setEnabled(False)
        else:
            self.btn_center_m.setText("🎯 Fix Weight at Center (0 kg)")
            self.btn_center_m.setStyleSheet("background-color: #34495e; color: white; padding: 5px; border-radius: 3px;")
            
            # Release control back to user
            self.slider_m.setEnabled(True)
            self.btn_lock_m.setEnabled(True)

    def toggle_lock_kpf(self, checked):
        self.ai_lock_kpf = checked
        if checked:
            self.btn_lock_kpf.setText("🔒 Shift Gain: LOCKED")
            self.btn_lock_kpf.setStyleSheet("background-color: #e67e22; color: white; padding: 5px; border-radius: 3px; font-weight: bold;")
        else:
            self.btn_lock_kpf.setText("🔓 Shift Gain: AUTO")
            self.btn_lock_kpf.setStyleSheet("background-color: #34495e; color: white; padding: 5px; border-radius: 3px;")

    def toggle_lock_kps(self, checked):
        self.ai_lock_kps = checked
        if checked:
            self.btn_lock_kps.setText("🔒 Steer Gain: LOCKED")
            self.btn_lock_kps.setStyleSheet("background-color: #e67e22; color: white; padding: 5px; border-radius: 3px; font-weight: bold;")
        else:
            self.btn_lock_kps.setText("🔓 Steer Gain: AUTO")
            self.btn_lock_kps.setStyleSheet("background-color: #34495e; color: white; padding: 5px; border-radius: 3px;")

    def toggle_pause(self, checked):
        self.is_paused = checked
        if checked:
            self.btn_pause.setText("▶ RESUME")
            self.btn_pause.setStyleSheet("background-color: #2ecc71; color: white; padding: 10px; font-weight: bold; border-radius: 5px;")
        else:
            self.btn_pause.setText("⏸ PAUSE")
            self.btn_pause.setStyleSheet("background-color: #e67e22; color: white; padding: 10px; font-weight: bold; border-radius: 5px;")

    def toggle_slowmo(self, checked):
        self.is_slowmo = checked
        if checked:
            self.btn_slowmo.setStyleSheet("background-color: #8e44ad; color: white; padding: 10px; font-weight: bold; border-radius: 5px; border: 2px solid white;")
        else:
            self.btn_slowmo.setStyleSheet("background-color: #9b59b6; color: white; padding: 10px; font-weight: bold; border-radius: 5px;")

    def start_drag(self, x, y):
        self.is_dragging = True
        self.drag_start_x = x
        self.drag_start_y = y
        self.drag_dx = 0.0
        self.drag_dy = 0.0

    def update_drag(self, x, y):
        self.drag_dx = self.drag_start_x - x
        self.drag_dy = self.drag_start_y - y

    def end_drag(self, x, y):
        self.is_dragging = False
        self.vec_slingshot.update(0, 0, 0, 0)
        kick_magnitude = self.drag_dx * 3.0 
        self.sim.kick(kick_magnitude)

    def reset_simulation(self):
        self.sim.reset()
        
        self.current_phi = 0.0
        self.current_dphi = 0.0
        self.current_xm = 0.0
        self.current_delta = 0.0
        self.current_tg = 0.0
        self.current_tf = 0.0
        self.current_ts = 0.0
        self.current_tnet = 0.0
        self.current_t = 0.0

        self.I_est = 150.0
        self.C_est = -9.81
        self.S_est = -500.0

        self.t_data.fill(0)
        self.phi_data.fill(0)
        self.xm_data.fill(0)
        self.tg_data.fill(0)
        self.tf_data.fill(0)
        self.ts_data.fill(0)
        self.tnet_data.fill(0)
        self.ptr = 0 
        
        empty = np.array([])
        self.curve_phi.setData(empty, empty)
        self.curve_xm.setData(empty, empty)
        self.curve_tg.setData(empty, empty)
        self.curve_tf.setData(empty, empty)
        self.curve_ts.setData(empty, empty)
        self.curve_tnet.setData(empty, empty)
        
        self.slider_v.set_value(2.0)
        
        if self.ai_center_m:
            self.slider_m.set_value(0.0)
        else:
            self.slider_m.set_value(15.0)
            
        self.slider_kpf.set_value(50.0)
        self.slider_kps.set_value(0.5)

        if self.btn_pause.isChecked():
            self.btn_pause.setChecked(False)
            self.toggle_pause(False)
        if self.btn_slowmo.isChecked():
            self.btn_slowmo.setChecked(False)
            self.toggle_slowmo(False)

    def process_onboard_ai(self, phi, dphi):
        """MIMO Analytical Inverse Dynamics Controller"""
        if self.sim.fallen():
            self.ai_hud.setText("[SYSTEM HALTED]\nBIKE HAS FALLEN")
            self.ai_hud.setColor('#e74c3c')
            return

        abs_phi = abs(phi)
        abs_dphi = abs(dphi)
        deg_phi = math.degrees(abs_phi)
        
        current_m = self.slider_m.current_val
        kpf = self.slider_kpf.current_val
        kps = self.slider_kps.current_val
        current_v = self.slider_v.current_val
        
        # Consolidate standard manual lock and the new centered lock
        mass_is_locked = self.ai_lock_m or self.ai_center_m
        
        # Check Override Lock for Shift Gain (Kp)
        if not self.ai_lock_kpf:
            if kpf != 50.0:
                self.slider_kpf.set_value(50.0)
                kpf = 50.0

        # --- 1. SYSTEM IDENTIFICATION (Learn the physics dynamically) ---
        if abs(self.current_ddphi) > 1e-3:
            inst_I = self.current_tnet / self.current_ddphi
            if 10.0 < inst_I < 1000.0:
                self.I_est = 0.95 * self.I_est + 0.05 * inst_I

        eff_cos = max(0.05, math.cos(abs_phi))

        if current_m > 0.5 and abs_phi > 0.05:
            inst_C = self.current_tf / (current_m * kpf * phi * eff_cos)
            self.C_est = 0.95 * self.C_est + 0.05 * inst_C

        if kps > 0.01 and abs_phi > 0.05:
            inst_S = self.current_ts / (kps * phi)
            self.S_est = 0.95 * self.S_est + 0.05 * inst_S

        # PREVENT UNBOUND LOCAL ERROR: Initialize variable before logic
        intervention_needed = 0.0

        # --- 2. DEADBAND ---
        if deg_phi < 1.5 and abs_dphi < 0.08:
            target_m = 0
            target_kps = np.clip(1.5 - 0.05 * current_v, 0.2, 2.0)
            state = f"EQUILIBRIUM"
            color = '#2ecc71' # Green
            
        else:
            # --- 3. MIMO ALLOCATION ALGORITHM ---
            wn = 6.0    
            zeta = 1.0  
            ddphi_target = -(wn**2) * phi - (2 * zeta * wn) * dphi
            
            tnet_target = self.I_est * ddphi_target
            intervention_needed = tnet_target - self.current_tg

            tf_per_m = self.C_est * kpf * phi * eff_cos
            ts_per_kps = self.S_est * phi

            if mass_is_locked and self.ai_lock_kps:
                # BOTH actuators are manually locked by the user
                target_m = current_m
                target_kps = kps
                state = "FULL MANUAL\n(Actuators Locked)"
                color = '#95a5a6' # Grey

            elif mass_is_locked and not self.ai_lock_kps:
                # User locked mass! We MUST balance using steering only.
                tf_actual = self.current_tf
                ts_needed = intervention_needed - tf_actual
                target_kps = ts_needed / ts_per_kps if abs(ts_per_kps) > 1e-3 else 1.0
                target_m = current_m
                state = "STEER OVERDRIVE\n(Mass is Locked)"
                color = '#9b59b6' # Purple
                
            elif self.ai_lock_kps and not mass_is_locked:
                # User locked steer! We MUST balance using mass only.
                ts_actual = self.current_ts
                tf_needed = intervention_needed - ts_actual
                target_m = tf_needed / tf_per_m if abs(tf_per_m) > 1e-3 else 0.0
                target_kps = kps
                state = "MASS OVERDRIVE\n(Steer is Locked)"
                color = '#e74c3c' # Red
                
            else:
                # Fully automatic AI allocation mode
                target_kps = np.clip(1.5 - 0.05 * current_v, 0.2, 2.0)
                ts_expected = ts_per_kps * target_kps
                tf_needed = intervention_needed - ts_expected
                target_m = tf_needed / tf_per_m if abs(tf_per_m) > 1e-3 else 0.0
                
                if eff_cos < 0.6: 
                    state = f"GEOMETRY LIMIT\nCos(phi) = {eff_cos:.2f}"
                    color = '#e67e22' # Orange
                else:
                    state = "MIMO ALLOCATION\nSteer + Mass Mode"
                    color = '#f1c40f' # Yellow

            target_m = int(np.clip(target_m, 0, 50))
            target_kps = np.clip(target_kps, 0.0, 5.0)

        # --- 4. FAST ACTUATOR CONTROL ---
        
        if not mass_is_locked:
            new_m = self.slider_m.current_val
            diff = target_m - new_m
            if diff > 0: new_m += min(diff, 10) 
            elif diff < 0: new_m -= min(-diff, 10)
            self.slider_m.set_value(new_m)

        if not self.ai_lock_kps:
            new_kps = self.slider_kps.current_val + (target_kps - self.slider_kps.current_val) * 0.5
            self.slider_kps.set_value(new_kps)

        # Update HUD Display
        lock_status = []
        if mass_is_locked: lock_status.append("M")
        if self.ai_lock_kpf: lock_status.append("Kp")
        if self.ai_lock_kps: lock_status.append("Ks")
        lock_str = f" [OVRD: {','.join(lock_status)}]" if lock_status else ""
        
        self.ai_hud.setText(f"[MIMO AI: ACTIVE]{lock_str}\nMODE: {state}\nTorque Rqd: {intervention_needed:+.1f} Nm")
        self.ai_hud.setColor(color)

    def update_sim(self):
        # 1. Step Physics (Only if not paused)
        if not self.is_paused:
            steps = 1 if self.is_slowmo else 3
            for _ in range(steps):
                self.current_phi, self.current_dphi, self.current_xm, self.current_delta = self.sim.step()
                
            self.current_tg, self.current_tf, self.current_ts, self.current_td, self.current_tnet, self.current_ddphi, self.current_t = self.sim.get_torques()

            # 2. RUN ONBOARD AI
            if self.auto_pilot_enabled:
                self.process_onboard_ai(self.current_phi, self.current_dphi)

            # 3. Update Rolling Graphs
            self.t_data = np.roll(self.t_data, -1)
            self.phi_data = np.roll(self.phi_data, -1)
            self.xm_data = np.roll(self.xm_data, -1)
            self.tg_data = np.roll(self.tg_data, -1)
            self.tf_data = np.roll(self.tf_data, -1)
            self.ts_data = np.roll(self.ts_data, -1)
            self.tnet_data = np.roll(self.tnet_data, -1)
            
            self.t_data[-1] = self.current_t
            self.phi_data[-1] = self.current_phi
            self.xm_data[-1] = self.current_xm
            self.tg_data[-1] = self.current_tg
            self.tf_data[-1] = self.current_tf
            self.ts_data[-1] = self.current_ts
            self.tnet_data[-1] = self.current_tnet
            
            if self.ptr < self.hist_len:
                self.ptr += 1
                
            if self.ptr > 1:
                t_plot = self.t_data[-self.ptr:]
                self.curve_phi.setData(t_plot, self.phi_data[-self.ptr:])
                self.curve_xm.setData(t_plot, self.xm_data[-self.ptr:])
                
                self.curve_tg.setData(t_plot, self.tg_data[-self.ptr:])
                self.curve_tf.setData(t_plot, self.tf_data[-self.ptr:])
                self.curve_ts.setData(t_plot, self.ts_data[-self.ptr:])
                self.curve_tnet.setData(t_plot, self.tnet_data[-self.ptr:])

        # 4. Update Visuals
        L = 1.0
        hx = math.sin(self.current_phi) * L
        hy = math.cos(self.current_phi) * L
        
        cg_x, cg_y = hx * 0.5, hy * 0.5
        mx = cg_x + math.cos(self.current_phi) * self.current_xm
        my = cg_y - math.sin(self.current_phi) * self.current_xm
        
        self.bike_line.setData([0, hx], [0, hy])
        self.mass_dot.setData([mx], [my])
        
        lat_nx = math.cos(self.current_phi)
        lat_ny = -math.sin(self.current_phi)
        v_scale = 0.0005 

        self.vec_tg.update(cg_x, cg_y, lat_nx * self.current_tg * v_scale, lat_ny * self.current_tg * v_scale)
        self.vec_tf.update(cg_x, cg_y, lat_nx * self.current_tf * v_scale, lat_ny * self.current_tf * v_scale)
        self.vec_ts.update(cg_x, cg_y, lat_nx * self.current_ts * v_scale, lat_ny * self.current_ts * v_scale)
        self.vec_tnet.update(cg_x, cg_y, lat_nx * self.current_tnet * v_scale, lat_ny * self.current_tnet * v_scale)

        if self.is_dragging:
            self.vec_slingshot.update(cg_x, cg_y, self.drag_dx, self.drag_dy)

        dash_str = (
            f"KINEMATICS:\n"
            f" Lean  (phi) = {self.current_phi:+.3f} rad\n"
            f" Mass  (x_m) = {self.current_xm:+.3f} m\n"
            f" Steer (del) = {self.current_delta:+.3f} rad\n\n"
            f"TORQUES:\n"
            f" Gravity = {self.current_tg:>+7.1f} Nm\n"
            f" Weight  = {self.current_tf:>+7.1f} Nm\n"
            f" Steer   = {self.current_ts:>+7.1f} Nm\n"
            f" -----------------\n"
            f" NET TRQ = {self.current_tnet:>+7.1f} Nm"
        )
        self.dash_text.setText(dash_str)
        
        if self.sim.fallen():
            self.alert_text.setText("FALLEN!")
        else:
            self.alert_text.setText("")

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    
    palette = QtGui.QPalette()
    palette.setColor(QtGui.QPalette.ColorRole.Window, QtGui.QColor(20, 20, 20))
    palette.setColor(QtGui.QPalette.ColorRole.WindowText, QtCore.Qt.GlobalColor.white)
    app.setPalette(palette)
    
    window = MotoProApp()
    window.show()
    sys.exit(app.exec())