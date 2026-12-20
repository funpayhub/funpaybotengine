from __future__ import annotations


__all__ = ('bot_logger', 'session_logger', 'dispatcher_logger', 'runner_logger')


from logging import getLogger


bot_logger = getLogger('funpaybotengine.bot')
session_logger = getLogger('funpaybotengine.session')
dispatcher_logger = getLogger('funpaybotengine.dispatcher')
runner_logger = getLogger('funpaybotengine.runner')
