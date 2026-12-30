from __future__ import annotations


__all__ = (
    'MessageTextError',
    'MessageTextTooLongError',
    'MessageWordTooLongError',
    'TooManyLinesError',
    'EmptyMessageError',
)


from funpaybotengine.exceptions.base import FunPayBotEngineError


class MessageTextError(FunPayBotEngineError, ValueError):
    """
    Base class for errors of message texts that do not meet FunPay rules.

    :param message_text: Message text that was checked.
    """

    def __init__(self, message_text: str):
        args = (
            f"Message text '{message_text}' does not meet FunPay rules.",
            message_text,
        )
        super().__init__(*args)

        self.message_text = message_text
        self.max_text_length = 2000
        self.max_word_length = 160
        self.max_lines_amount = 20


class MessageTextTooLongError(MessageTextError):
    """
    Message text is longer than 2000 characters.

    Characters are counted as UTF-16 code units, so an emoji counts as 2.
    """

    def __str__(self) -> str:
        length = len(self.message_text.encode('utf-16-le')) // 2
        return f'Message text is too long ({length} > {self.max_text_length}).'


class MessageWordTooLongError(MessageTextError):
    """
    Message text has a word longer than 160 characters.

    Characters are counted as UTF-16 code units, so an emoji counts as 2.
    """

    def __str__(self) -> str:
        lengths = {i: len(i.encode('utf-16-le')) // 2 for i in self.message_text.split()}
        big_words = {k: v for k, v in lengths.items() if v > self.max_word_length}
        words_sizes = [f'{i} > {self.max_word_length}' for i in big_words.values()]
        return f'Words {list(big_words)} are too long ({", ".join(words_sizes)}).'


class TooManyLinesError(MessageTextError):
    """Message text has more than 20 lines."""

    def __str__(self) -> str:
        return (
            f'Too many lines ({self.message_text.count(chr(10)) + 1} > {self.max_lines_amount}).'
        )


class EmptyMessageError(MessageTextError):
    """Message text is empty."""

    def __str__(self) -> str:
        return 'Message text is empty.'
