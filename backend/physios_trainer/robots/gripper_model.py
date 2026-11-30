# Copyright 2026 ROBOTIS CO., LTD.
# Licensed under the Apache License, Version 2.0

"""Your own gripper for the simulated follower: a URDF (and its meshes) merged into the robot.

The upload is inspected (links, joints, which joint opens the gripper), then merged into the
robot's URDF at an attach link: every link and joint of the gripper gets the prefix ``sg_`` so
nothing clashes with the arm, the one actuated joint is renamed ``sim_gripper`` (0 = open,
``travel`` = closed, in metres or radians, like the built-in gripper) and the other moving joints
must follow it with a <mimic>. Meshes are copied next to the robot's own under ``_sim_gripper/``.
Nothing is sent to a real robot.
"""

import math
import re
import xml.etree.ElementTree as ET

from . import urdf as urdf_checks
from .gripper import JOINT, GripperError

PREFIX = 'sg_'
MESH_DIR = '_sim_gripper'
MOUNT = 'sim_gripper_mount'
MOVING = ('revolute', 'continuous', 'prismatic')


def _floats(text, n, default):
    try:
        v = [float(x) for x in (text or '').split()]
    except ValueError:
        return list(default)
    return v if len(v) == n else list(default)


def _rot(rpy):
    r, p, y = rpy
    cr, sr, cp, sp, cy, sy = math.cos(r), math.sin(r), math.cos(p), math.sin(p), math.cos(y), math.sin(y)
    return [[cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
            [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
            [-sp, cp * sr, cp * cr]]


def _rpy(m):
    sp = -m[2][0]
    if abs(sp) < 0.999999:
        return [math.atan2(m[2][1], m[2][2]), math.asin(sp), math.atan2(m[1][0], m[0][0])]
    return [math.atan2(-m[1][2], m[1][1]), math.copysign(math.pi / 2, sp), 0.0]


def _mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def _axis_rot(axis, angle):
    n = math.sqrt(sum(a * a for a in axis)) or 1.0
    x, y, z = (a / n for a in axis)
    c, s, t = math.cos(angle), math.sin(angle), 1 - math.cos(angle)
    return [[t * x * x + c, t * x * y - s * z, t * x * z + s * y],
            [t * x * y + s * z, t * y * y + c, t * y * z - s * x],
            [t * x * z - s * y, t * y * z + s * x, t * z * z + c]]


def _fmt(v):
    return ' '.join('%.6g' % x for x in v)


def _parse(text):
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        raise GripperError('The gripper model is not valid XML.')
    if root.tag != 'robot':
        raise GripperError('The gripper model is not a URDF (no <robot> element).')
    return root


def inspect(text, files=(), urdf_dir=''):
    """What a gripper URDF offers: its links, joints, the root link, the joints that can open
    it and notes. ``files``: the paths of the uploaded files, to find its meshes."""
    root = _parse(text)
    links = [l.get('name') for l in root.findall('link')]
    if not links:
        raise GripperError('The gripper model has no links.')
    joints, children = [], set()
    for j in root.findall('joint'):
        lim, mi = j.find('limit'), j.find('mimic')
        c = j.find('child')
        if c is not None:
            children.add(c.get('link'))
        joints.append({
            'name': j.get('name'), 'type': j.get('type'),
            'parent': (j.find('parent').get('link') if j.find('parent') is not None else None),
            'child': c.get('link') if c is not None else None,
            'lower': float(lim.get('lower')) if lim is not None and lim.get('lower') else None,
            'upper': float(lim.get('upper')) if lim is not None and lim.get('upper') else None,
            'mimic': mi.get('joint') if mi is not None else None})
    roots = [l for l in links if l not in children]
    notes, missing = [], []
    for l in root.findall('link'):
        if not l.findall('collision'):
            notes.append('Link "%s" has no collision geometry: its visual shape is used.' % l.get('name'))
        for me in l.iter('mesh'):
            fn = me.get('filename') or ''
            if files and not urdf_checks.resolve_mesh(fn, list(files), urdf_dir):
                missing.append(fn)
    actuated = [j['name'] for j in joints if j['type'] in ('revolute', 'prismatic')
                and not j['mimic'] and j['lower'] is not None and j['upper'] is not None
                and j['upper'] > j['lower']]
    return {'links': links, 'joints': joints, 'root_link': roots[0] if len(roots) == 1 else None,
            'roots': roots, 'actuated_candidates': actuated, 'missing_meshes': sorted(set(missing)),
            'notes': notes[:6]}


def options(raw, info):
    """Clean options for a model gripper: the joint that opens it and which end is closed."""
    raw = raw or {}
    act = raw.get('actuated')
    cands = info['actuated_candidates']
    if not act:
        if len(cands) != 1:
            raise GripperError('Choose the joint that opens and closes the gripper (%s).' %
                               (', '.join(cands) or 'none has limits'))
        act = cands[0]
    if act not in cands:
        raise GripperError('"%s" cannot be the gripper joint: it must be a revolute or prismatic '
                           'joint with limits that is not a mimic.' % act)
    closed = raw.get('closed_at', 'upper')
    if closed not in ('upper', 'lower'):
        raise GripperError('The closed end must be "upper" or "lower" limit.')
    j = next(x for x in info['joints'] if x['name'] == act)
    xyz = [float(v) for v in raw.get('xyz') or [0, 0, 0]]
    rpy = [float(v) for v in raw.get('rpy') or [0, 0, 0]]
    if len(xyz) != 3 or len(rpy) != 3:
        raise GripperError('The mounting offset needs x, y, z and roll, pitch, yaw.')
    moving = [x['name'] for x in info['joints'] if x['type'] in MOVING and x['name'] != act
              and (x['mimic'] != act)]
    if moving:
        raise GripperError('Joint "%s" moves on its own: make it a <mimic> of "%s" or fixed.' %
                           (moving[0], act))
    if len(info['roots']) != 1:
        raise GripperError('The gripper model must have a single root link (found %d).' %
                           len(info['roots']))
    return {'model': True, 'actuated': act, 'closed_at': closed, 'xyz': xyz, 'rpy': rpy,
            'attach_link': raw.get('attach_link') or None, 'fingers': 0,
            'travel': round(j['upper'] - j['lower'], 6), 'unit': j['type']}


def travel(o):
    return float(o['travel'])


def merge(robot_text, o, model_text, copy_mesh):
    """``robot_text`` with the model gripper added at ``o['attach_link']``. ``copy_mesh(fn)``
    stores a mesh of the model and returns the filename to write in its place."""
    root = _parse(model_text)
    info = inspect(model_text)
    act = o['actuated']
    aj = next(j for j in root.findall('joint') if j.get('name') == act)
    lim = aj.find('limit')
    lo, hi = float(lim.get('lower')), float(lim.get('upper'))
    # the joint value 0 = open: shift when closed is the upper limit, mirror when it is the lower
    flip = o['closed_at'] == 'lower'
    base = hi if flip else lo
    ax_el = aj.find('axis')
    axis = _floats(ax_el.get('xyz') if ax_el is not None else '', 3, [1, 0, 0])
    org = aj.find('origin')
    oxyz = _floats(org.get('xyz') if org is not None else '', 3, [0, 0, 0])
    orpy = _floats(org.get('rpy') if org is not None else '', 3, [0, 0, 0])
    if aj.get('type') == 'prismatic':
        n = math.sqrt(sum(a * a for a in axis)) or 1.0
        oxyz = [oxyz[i] + axis[i] / n * base for i in range(3)]
    else:
        orpy = _rpy(_mul(_rot(orpy), _axis_rot(axis, base)))
    ren = {l.get('name'): PREFIX + l.get('name') for l in root.findall('link')}
    jren = {j.get('name'): PREFIX + j.get('name') for j in root.findall('joint')}
    jren[act] = JOINT
    out = []
    for l in root.findall('link'):
        l.set('name', ren[l.get('name')])
        for me in l.iter('mesh'):
            me.set('filename', copy_mesh(me.get('filename') or ''))
        for mat in l.iter('material'):        # a material name may repeat across the robot
            if mat.get('name'):
                mat.set('name', PREFIX + mat.get('name'))
        out.append(ET.tostring(l, encoding='unicode'))
    for j in root.findall('joint'):
        j.set('name', jren[j.get('name')])
        for tag in ('parent', 'child'):
            e = j.find(tag)
            e.set('link', ren[e.get('link')])
        if j.get('name') == JOINT:
            e = j.find('origin')
            if e is None:
                e = ET.SubElement(j, 'origin')
            e.set('xyz', _fmt(oxyz))
            e.set('rpy', _fmt(orpy))
            if flip:
                ax = j.find('axis')
                if ax is None:
                    ax = ET.SubElement(j, 'axis')
                ax.set('xyz', _fmt([-a for a in axis]))
            lm = j.find('limit')
            lm.set('lower', '0')
            lm.set('upper', '%.6g' % (hi - lo))
        mi = j.find('mimic')
        if mi is not None:
            if mi.get('joint') != act:
                raise GripperError('Joint "%s" mimics "%s", not the gripper joint.' %
                                   (j.get('name'), mi.get('joint')))
            mult = float(mi.get('multiplier') or 1.0)
            off = float(mi.get('offset') or 0.0)
            mi.set('joint', JOINT)
            # q_act = base + s * q_new (s = -1 when mirrored): re-express the mimic
            s = -1.0 if flip else 1.0
            mi.set('multiplier', '%.6g' % (mult * s))
            mi.set('offset', '%.6g' % (off + mult * base))
        out.append(ET.tostring(j, encoding='unicode'))
    link = o['attach_link']
    mount = ('<joint name="%s" type="fixed"><parent link="%s"/><child link="%s"/>'
             '<origin xyz="%s" rpy="%s"/></joint>' % (
                 MOUNT, link, ren[info['roots'][0]], _fmt(o['xyz']), _fmt(o['rpy'])))
    idx = robot_text.rfind('</robot>')
    if idx < 0:
        raise GripperError('The robot model does not look like a URDF.')
    body = '\n'.join('  ' + re.sub(r'\s+xmlns(:\w+)?="[^"]*"', '', x) for x in out)
    return robot_text[:idx] + '  ' + mount + '\n' + body + '\n' + robot_text[idx:]
