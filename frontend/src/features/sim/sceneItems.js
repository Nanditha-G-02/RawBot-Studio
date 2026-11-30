// Copyright 2026 ROBOTIS CO., LTD.
// Licensed under the Apache License, Version 2.0

// The scene of a plan episode: its objects and targets where the episode places them, in metres
// and degrees in the robot base frame (the frame of the simulated world and of MuJoCo).
// the optional body of an object (shape, height, mass, friction, water fill) in metres and kilograms
function bodyFields(item) {
  if (item.role === 'target') return {};
  const out = {};
  if (item.shape) out.shape = item.shape;
  if (item.height_mm) out.height = item.height_mm / 1000;
  if (item.mass_g) out.mass = item.mass_g / 1000;
  if (item.friction) out.friction = item.friction;
  if (item.fill) out.fill = item.fill;
  return out;
}

export default function sceneItems(plan, episode) {
  if (!plan || !episode) return [];
  return (episode.placements || [])
    .map((p) => {
      const item = (plan.task?.items || []).find((i) => i.id === p.item_id);
      if (!item) return null;
      return {
        id: item.id,
        name: item.name,
        role: item.role === 'target' ? 'target' : 'object',
        x: p.x_mm / 1000,
        y: p.y_mm / 1000,
        yaw: p.yaw_deg || 0,
        size: (item.size_mm || (item.role === 'target' ? 80 : 30)) / 1000,
        color: item.color,
        ...bodyFields(item),
      };
    })
    .filter(Boolean);
}
