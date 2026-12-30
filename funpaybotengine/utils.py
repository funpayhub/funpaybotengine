from __future__ import annotations


__all__ = (
    'tag',
    'check_message_text',
    'enforce_message_text_whitespaces',
    'simulate_text',
)

import re
import random
import string
import unicodedata

from funpaybotengine.exceptions import (
    EmptyMessageError,
    TooManyLinesError,
    MessageTextTooLongError,
    MessageWordTooLongError,
)


def tag() -> str:
    """
    Generate a random lowercase string tag used to identify the first request
    in a pagination sequence.
    """
    return ''.join(random.choice(string.ascii_lowercase) for _ in range(8))


def check_message_text(message_text: str, /) -> None:
    """
    Check that FunPay accepts the message text, as FunPay counts it: in the text as sent,
    tags (e.g. the ones added by :func:`enforce_message_text_whitespaces`) included.

        - Max message length: 2000 UTF-16 code units (an emoji counts as 2).
        - Max word length: 160 UTF-16 code units. Words are separated by whitespaces.
        - Max lines amount: 20.

    If it doesn't, raises an exception.

    :param message_text: The message text as sent.
    """
    max_message_len = 2000
    max_word_len = 160
    max_lines = 20

    if not message_text:
        raise EmptyMessageError(message_text=message_text)

    if len(message_text.encode('utf-16-le')) // 2 > max_message_len:
        raise MessageTextTooLongError(message_text=message_text)

    if any(len(i.encode('utf-16-le')) // 2 > max_word_len for i in message_text.split()):
        raise MessageWordTooLongError(message_text=message_text)

    if message_text.count('\n') + 1 > max_lines:
        raise TooManyLinesError(message_text=message_text)


_TAG = re.compile(r'\[/?[a-z]+(?:=[^]]*)?]')
_TAG_2 = re.compile(r'\[([a-z]+)(?:=[^]]*)?](.*?)\[/\1]', flags=re.DOTALL)
_REMOVED_CHARS = re.compile(r'[\r\x00\x80-\x9f\u00ad]')
_EDGE_WHITESPACES = ' \t\n\x0b'


def enforce_message_text_whitespaces(
    message_text: str,
    /,
    enforce_spaces: bool = True,
    enforce_line_breaks: bool = True,
) -> str:
    """
    Preserve the whitespaces that FunPay would remove from the message text.

    FunPay trims the text, trims spaces and tabs around line breaks and replaces 3 or more
    consecutive line breaks with 2. This inserts an empty tag ``[a][/a]`` (which FunPay removes,
    keeping the whitespaces next to it) only where these rules would apply. Tags of the text
    are left as they are, FunPay removes them.

    :param message_text: The original message text.
    :param enforce_spaces: If ``True``, preserves leading, trailing and around line breaks spaces.
    :param enforce_line_breaks: If ``True``, preserves leading, trailing and consecutive
        line breaks.
    :return: The message text with the whitespaces preserved.
    """
    message_text = message_text.replace('\r', '')

    name = 'a'
    while re.search(rf'\[/?{name}[\]=]', message_text):
        name += 'a'
    tag = f'[{name}][/{name}]'

    if enforce_line_breaks:
        message_text = re.sub(
            r'\n{3,}',
            lambda match: tag.join(re.findall(r'\n\n?', match.group())),
            message_text,
        )
    if enforce_spaces:
        message_text = re.sub(r'(?<=[ \t])(?=\n)|(?<=\n)(?=[ \t])', tag, message_text)

    def protected(char: str) -> bool:
        flag = enforce_line_breaks if char == '\n' else enforce_spaces
        return flag and char in _EDGE_WHITESPACES

    if message_text and protected(message_text[0]):
        message_text = tag + message_text
    if message_text and protected(message_text[-1]):
        message_text += tag

    return message_text


def simulate_text(message_text: str, /) -> str:
    """
    Return the message text the way FunPay stores it (as plain text, like funpayparsers
    returns it).

    FunPay drops some characters (see :data:`_REMOVED_CHARS`), normalizes the text to NFC,
    trims it, trims spaces and tabs around line breaks, replaces 3 or more consecutive line
    breaks with 2 and removes tags.

    FunPay rejects texts with unpaired tags or over its length and lines limits, which is
    not checked here.

    :param message_text: The message text as sent.
    :return: The message text as FunPay stores it.
    """
    message_text = _REMOVED_CHARS.sub('', message_text)
    message_text = unicodedata.normalize('NFC', message_text)
    message_text = message_text.strip(_EDGE_WHITESPACES)
    message_text = re.sub(r'[ \t]*\n[ \t]*', '\n', message_text)
    message_text = re.sub(r'\n{3,}', '\n\n', message_text)
    message_text = _TAG.sub('', message_text)
    return _TAG_2.sub(r'\2', message_text)
