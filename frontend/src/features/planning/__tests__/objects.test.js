import React, { useState } from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { ItemsEditor } from '../editors';
import sceneItems from '../../sim/sceneItems';
import { OBJECT_PRESETS, presetFields } from '../objectPresets';

function Harness({ initial }) {
  const [items, setItems] = useState(initial);
  window.__items = items;
  return <ItemsEditor items={items} onChange={setItems} />;
}

const base = [{ id: 'tgt1', name: 'Tray', role: 'target', size_mm: 80, color: '#8A6D3B' }];

test('the library has a glass of water with a rigid water fill', () => {
  const glass = presetFields('glass');
  expect(glass.shape).toBe('cylinder');
  expect(glass.fill).toBeGreaterThan(0);
  expect(OBJECT_PRESETS.map((p) => p.key)).toEqual(['cube', 'cylinder', 'sphere', 'bottle', 'glass']);
});

test('adding a glass from the library puts its body in the plan and shows the water note', () => {
  render(<Harness initial={base} />);
  fireEvent.change(screen.getByLabelText('Add an object from the library'), { target: { value: 'glass' } });
  const glass = window.__items.find((i) => i.role === 'object');
  expect(glass).toMatchObject({ shape: 'cylinder', size_mm: 65, height_mm: 100, mass_g: 150, fill: 0.8 });
  expect(screen.getByText(/rigid stand-in/i)).toBeInTheDocument();
  expect(screen.getByText(/at least\s*110 mm/i)).toBeInTheDocument(); // a 65 mm glass needs an opening of at least 110 mm
});

test('the scene sent to the simulator carries the object body in metres and kilograms', () => {
  const plan = { task: { items: [{ id: 'g', name: 'Glass', role: 'object', size_mm: 65, ...presetFields('glass') }, ...base] } };
  const ep = { placements: [{ item_id: 'g', x_mm: 250, y_mm: 100 }, { item_id: 'tgt1', x_mm: 370, y_mm: 140 }] };
  const [glass, tray] = sceneItems(plan, ep);
  expect(glass).toMatchObject({ shape: 'cylinder', height: 0.1, mass: 0.15, friction: 1.2, fill: 0.8, size: 0.065 });
  expect(tray.shape).toBeUndefined(); // a target is a tray
});
