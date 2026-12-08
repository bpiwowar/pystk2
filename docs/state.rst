.. _state:

Game state
==========

PySTK also exposes the internal state of the game.

.. include:: auto/state.grst


Projectiles
-----------

After ``world.update()``, ``world.projectiles`` contains the bowling balls,
cakes, plungers and rubber balls currently in flight. Each snapshot includes
a race-local shot ``id``, the firing kart's ``owner_id`` (a ``Kart.id``),
a ``Powerup.Type``, world ``location`` in metres and world ``velocity`` in m/s.
Velocity comes from the rigid body for physics-driven shots. For the
spline-driven rubber ball it is the displacement over the last physics update
divided by the elapsed time. An attached plunger leaves the list even while
its rubber band is active.

Call ``world.update(projectile_line_of_sight=True)`` to populate
``shot.line_of_sight[i]`` for each kart in ``world.karts``. The ray runs
from the kart's centre to the shot against the static track collision mesh.
Without that option the flag list is empty. Older saved worlds have no
recorded projectile entries.
