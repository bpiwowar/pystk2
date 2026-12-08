.. _race_action:

Action
------

The `Race.step` function takes an optional action or list of actions as an input.

To fire a directional item behind the kart, pass
``pystk2.Action(look_back=True, fire=True)`` to ``Race.step``.
The look-back button defaults to ``False`` on each new action.

.. include:: auto/action.grst
