/* moto_physics.c */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <math.h>

typedef struct {
    PyObject_HEAD
    double M, m, H, L, v, C, tau, Kp_fluid, Kd_fluid, Kp_steer;
    double g, I, phi, dphi, x_m, delta, time, dt;
    double tau_gravity, tau_fluid, tau_steer, tau_damp, tau_net, ddphi;
    double pending_M, pending_m, pending_H, pending_L, pending_v;
    double pending_C, pending_tau, pending_Kp_fluid, pending_Kd_fluid, pending_Kp_steer;
    int pending_dirty;
} SimObject;

static inline double sanitize(double val) { return (isnan(val) || isinf(val)) ? 0.0 : val; }
static inline double clamp(double v, double lo, double hi) {
    if (lo > hi) { double t = lo; lo = hi; hi = t; }
    return v < lo ? lo : v > hi ? hi : v;
}

static PyObject *Sim_new(PyTypeObject *type, PyObject *args, PyObject *kw) {
    SimObject *self = (SimObject *)type->tp_alloc(type, 0);
    if (!self) return NULL;
    self->g = 9.81; self->M = 200.0; self->m = 15.0;
    self->H = 0.7; self->L = 0.5; self->v = 2.0; self->C = 8.0; self->tau = 0.05;
    self->Kp_fluid = 40.0; self->Kd_fluid = 10.0; self->Kp_steer = 0.5;
    self->dt = 0.01; self->phi = 0.05; self->dphi = 0.0; self->x_m = 0.0; self->delta = 0.0; self->time = 0.0;
    self->tau_gravity = self->tau_fluid = self->tau_steer = self->tau_damp = self->tau_net = self->ddphi = 0.0;
    
    self->pending_M = self->M; self->pending_m = self->m; self->pending_H = self->H; self->pending_L = self->L;
    self->pending_v = self->v; self->pending_C = self->C; self->pending_tau = self->tau;
    self->pending_Kp_fluid = self->Kp_fluid; self->pending_Kd_fluid = self->Kd_fluid; self->pending_Kp_steer = self->Kp_steer;
    self->pending_dirty = 0;
    return (PyObject *)self;
}

static PyObject *Sim_step(SimObject *self, PyObject *args) {
    if (self->pending_dirty) {
        self->M = self->pending_M; self->m = self->pending_m; self->H = self->pending_H; self->L = self->pending_L;
        self->v = self->pending_v; self->C = self->pending_C; self->tau = self->pending_tau;
        self->Kp_fluid = self->pending_Kp_fluid; self->Kd_fluid = self->pending_Kd_fluid; self->Kp_steer = self->pending_Kp_steer;
        self->pending_dirty = 0;
    }

    double safe_H = self->H < 0.001 ? 0.001 : self->H;
    double safe_L = self->L < 0.001 ? 0.001 : self->L;
    
    self->I = (1.0/3.0) * self->M * safe_H * safe_H + self->m * (self->x_m * self->x_m + (safe_H * 0.5) * (safe_H * 0.5));
    double safe_I = self->I < 0.001 ? 0.001 : self->I;
    double safe_tau = self->tau < 0.001 ? 0.001 : self->tau;

    // FIX 1: If mass is < 0.01 kg, visually and mathematically lock position to 0.0
    double target_x = 0.0;
    if (self->m > 0.01) {
        target_x = clamp(-self->phi * self->Kp_fluid - self->dphi * self->Kd_fluid, -self->L, self->L);
    }
    self->x_m = sanitize(target_x + (self->x_m - target_x) * exp(-self->dt / safe_tau));
    
    double trail_effect = self->dphi * 0.1;
    self->delta = clamp(self->phi * self->Kp_steer + trail_effect, -1.2, 1.2);

    self->tau_gravity = self->M * self->g * safe_H * sin(self->phi);
    
    double H_m = safe_H * 0.5;
    self->tau_fluid   = self->m * self->g * (H_m * sin(self->phi) + self->x_m * cos(self->phi));
    
    // FIX 2: Calculate Ideal Centrifugal Steering Force
    double F_lat = (self->M * self->v * self->v * self->delta) / safe_L;
    
    // Introduce Real-World Tire Traction Limit (Friction Coefficient mu = 1.0)
    double max_F_lat = self->M * self->g * 1.0; 
    if (F_lat > max_F_lat) F_lat = max_F_lat;      // Front tire slips!
    if (F_lat < -max_F_lat) F_lat = -max_F_lat;    // Front tire slips!
    
    self->tau_steer = -F_lat * safe_H * cos(self->phi);
    
    double net_torque = sanitize(self->tau_gravity + self->tau_fluid + self->tau_steer);
    double ddp = net_torque / safe_I;

    double damp_factor = 1.0 + (self->C * self->dt) / safe_I;
    self->dphi = sanitize((self->dphi + ddp * self->dt) / damp_factor);
    self->dphi = clamp(self->dphi, -20.0, 20.0);
    self->phi = sanitize(self->phi + self->dphi * self->dt);

    if (self->phi > 1.57) { self->phi = 1.57; self->dphi = -0.3 * self->dphi; } 
    else if (self->phi < -1.57) { self->phi = -1.57; self->dphi = -0.3 * self->dphi; }

    self->tau_damp = -self->C * self->dphi;
    self->tau_net = net_torque + self->tau_damp;
    self->ddphi = self->tau_net / safe_I;
    self->time += self->dt;

    return Py_BuildValue("(dddd)", self->phi, self->dphi, self->x_m, self->delta);
}

static PyObject *Sim_set_param(SimObject *self, PyObject *args) {
    const char *name; double val;
    if (!PyArg_ParseTuple(args, "sd", &name, &val)) return NULL;
    val = sanitize(val);
    if (strcmp(name, "v") == 0) self->pending_v = val;
    else if (strcmp(name, "m") == 0) self->pending_m = val;
    else if (strcmp(name, "Kp_fluid") == 0) self->pending_Kp_fluid = val;
    else if (strcmp(name, "Kp_steer") == 0) self->pending_Kp_steer = val;
    self->pending_dirty = 1;
    Py_RETURN_NONE;
}

static PyObject *Sim_reset(SimObject *self, PyObject *args) {
    self->phi = 0.05; self->dphi = 0.0; self->x_m = 0.0; self->delta = 0.0; self->time = 0.0;
    self->tau_gravity = self->tau_fluid = self->tau_steer = self->tau_damp = self->tau_net = self->ddphi = 0.0;
    Py_RETURN_NONE;
}

static PyObject *Sim_kick(SimObject *self, PyObject *args) {
    double strength = 0.5;
    if (!PyArg_ParseTuple(args, "|d", &strength)) return NULL;
    self->dphi = sanitize(self->dphi + strength);
    Py_RETURN_NONE;
}

static PyObject *Sim_get_torques(SimObject *self, PyObject *args) {
    return Py_BuildValue("(ddddddd)", self->tau_gravity, self->tau_fluid, self->tau_steer, self->tau_damp, self->tau_net, self->ddphi, self->time);
}

static PyObject *Sim_fallen(SimObject *self, PyObject *args) {
    return PyBool_FromLong(fabs(self->phi) >= 1.56);
}

static PyMethodDef Sim_methods[] = {
    {"step",      (PyCFunction)Sim_step,      METH_NOARGS,  ""},
    {"set_param", (PyCFunction)Sim_set_param, METH_VARARGS, ""},
    {"reset",     (PyCFunction)Sim_reset,     METH_NOARGS,  ""},
    {"kick",      (PyCFunction)Sim_kick,      METH_VARARGS, ""},  
    {"get_torques",(PyCFunction)Sim_get_torques,METH_NOARGS,""},
    {"fallen",    (PyCFunction)Sim_fallen,    METH_NOARGS,  ""},
    {NULL, NULL, 0, NULL}
};

static PyTypeObject SimType = { PyVarObject_HEAD_INIT(NULL, 0) .tp_name = "moto_physics.Sim", .tp_basicsize = sizeof(SimObject), .tp_flags = Py_TPFLAGS_DEFAULT, .tp_new = Sim_new, .tp_methods = Sim_methods };
static PyModuleDef moduledef = { PyModuleDef_HEAD_INIT, "moto_physics", NULL, -1, NULL };
PyMODINIT_FUNC PyInit_moto_physics(void) {
    if (PyType_Ready(&SimType) < 0) return NULL;
    PyObject *m = PyModule_Create(&moduledef);
    Py_INCREF(&SimType); PyModule_AddObject(m, "Sim", (PyObject *)&SimType);
    return m;
}