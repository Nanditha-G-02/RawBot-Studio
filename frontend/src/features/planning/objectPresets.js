// Copyright 2026 ROBOTIS CO., LTD.
// Licensed under the Apache License, Version 2.0

// The objects a plan can pick up. Each is a rigid body in the simulation (a box, a cylinder or a
// sphere with a mass and a friction). A bottle or a glass "of water" is a cylinder whose weight
// includes the water at its fill level: a rigid stand-in, the liquid itself is not simulated.
export const OBJECT_PRESETS = [
  { key: 'cube', label: 'Cube', shape: 'cube', size_mm: 30, mass_g: 50, friction: 1.0 },
  { key: 'cylinder', label: 'Cylinder', shape: 'cylinder', size_mm: 40, height_mm: 60, mass_g: 80, friction: 1.0 },
  { key: 'sphere', label: 'Ball', shape: 'sphere', size_mm: 40, mass_g: 60, friction: 1.0 },
  { key: 'bottle', label: 'Water bottle (rigid water)', shape: 'cylinder', size_mm: 65, height_mm: 200, mass_g: 30, friction: 1.2, fill: 0.6, color: '#4C9BE8' },
  { key: 'glass', label: 'Glass of water (rigid water)', shape: 'cylinder', size_mm: 65, height_mm: 100, mass_g: 150, friction: 1.2, fill: 0.8, color: '#7FC8F8' },
];

export const SHAPE_OPTIONS = [
  { value: 'cube', label: 'Cube' },
  { value: 'cylinder', label: 'Cylinder' },
  { value: 'sphere', label: 'Ball' },
];

// the gripper's default opening: an object wider than this does not fit between the fingers
export const DEFAULT_GRIPPER_OPENING_MM = 80;

export function presetFields(key) {
  const p = OBJECT_PRESETS.find((x) => x.key === key) || OBJECT_PRESETS[0];
  const { label, key: _k, ...rest } = p; // eslint-disable-line no-unused-vars
  return { ...rest, preset_name: label };
}
