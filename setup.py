from setuptools import setup, Extension

module = Extension(
    'moto_physics', 
    sources=['moto_physics.c']
)

setup(
    name='MotoPhysics',
    version='1.0',
    description='C-Extension for MIMO Motorcycle Physics',
    ext_modules=[module]
)