from __future__ import annotations


__all__ = ('AioHttpSession',)


import time
import asyncio
from typing import TYPE_CHECKING, Any
from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from yarl import URL
from aiohttp import ClientError, TCPConnector, ClientSession, ClientTimeout
from aiohttp.hdrs import USER_AGENT, ACCEPT_LANGUAGE
from aiohttp_socks import ProxyError, ProxyConnector
from typing_extensions import Self

from funpaybotengine.loggers import session_logger as logger
from funpaybotengine.types.enums import Language
from funpaybotengine.client.session.base import Response, BaseSession, RawResponse
from funpaybotengine.exceptions.usage_errors import BotNotInitializedError
from funpaybotengine.exceptions.account_errors import BannedError
from funpaybotengine.exceptions.session_errors import NetworkError
from funpaybotengine.client.session.http_methods import HTTPMethod


if TYPE_CHECKING:
    from funpaybotengine.client.bot import Bot
    from funpaybotengine.methods.base import MethodR, FunPayMethod


def _is_new_api(method: FunPayMethod[Any]) -> bool:
    from funpaybotengine.methods.new_api.base import FunPayNewApiMethod  # circular import

    return isinstance(method, FunPayNewApiMethod)


class AioHttpSession(BaseSession):
    def __init__(self, proxy: str | None = None, headers: dict[str, str] | None = None) -> None:
        super().__init__()

        self._proxy = proxy
        self._default_headers = (
            headers
            if headers is not None
            else {
                USER_AGENT: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:140.0) '
                'Gecko/20100101 Firefox/140.0',
            }
        )

        self._conn: TCPConnector | None = None

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        await self.close()

    @asynccontextmanager
    async def _session(
        self, bot: Bot, new_session: bool = False
    ) -> AsyncGenerator[ClientSession, None]:
        if self._conn is None or self._conn.closed:
            self._conn = ProxyConnector.from_url(self._proxy) if self._proxy else TCPConnector()
        s = ClientSession('https://funpay.com', connector=self._conn, connector_owner=False)

        s.cookie_jar.update_cookies({'cookie_prefs': '1'})  # no 3rd-party cookies

        if bot.golden_key:
            s.cookie_jar.update_cookies({'golden_key': bot.golden_key})

        if not new_session:
            if bot.golden_seal:
                s.cookie_jar.update_cookies({'golden_seal': bot.golden_seal})
            if bot.phpsessid:
                s.cookie_jar.update_cookies({'PHPSESSID': bot.phpsessid})

        try:
            yield s
        finally:
            await s.close()

    async def close(self) -> None:
        if self._conn is not None and not self._conn.closed:
            await self._conn.close()

            # https://docs.aiohttp.org/en/stable/client_advanced.html#graceful-shutdown
            await asyncio.sleep(0.25)

    async def request(
        self, method: FunPayMethod[MethodR], bot: Bot, new_session: bool = False
    ) -> Response[MethodR]:
        headers = self._default_headers | await method.get_headers(bot)
        data = await method.get_data(bot)

        try:
            csrf_token = bot.csrf_token if (bot.csrf_token and not new_session) else ''
        except BotNotInitializedError:
            csrf_token = ''

        timeout = ClientTimeout(method.timeout)

        try:
            async with self._session(bot=bot, new_session=new_session) as s:
                url = await self.resolve_url(method, bot, s)
                # TODO: temporary implementation while the new FunPay API is not stable.
                if _is_new_api(method):
                    headers[ACCEPT_LANGUAGE] = self.resolve_locale(method, bot).appdata_alias

                logger.info('Making %s request to %s', method.method.name, url)
                start_time = time.monotonic()

                if method.method == HTTPMethod.GET:
                    resp = await s.get(url, params=data, timeout=timeout, headers=headers)

                elif method.method == HTTPMethod.POST:
                    if csrf_token and not method.send_data_as_json:
                        data = data | {'csrf_token': csrf_token}
                    kwargs = {'json' if method.send_data_as_json else 'data': data}

                    resp = await s.post(url, timeout=timeout, headers=headers, **kwargs)
                else:
                    raise ValueError(f'Unsupported HTTP method {method.method.name}.')

            logger.debug('%s : %d in %.3fs.', url, resp.status, time.monotonic() - start_time)

            if resp.url.parts[-1] == 'blocked' and resp.status == 200:
                raise BannedError(method=method)

            self.check_status_code(method, resp.status)

            raw_response = RawResponse(
                url=str(resp.real_url),
                status_code=resp.status,
                raw_response=await resp.text(),
                headers={k.lower(): v for k, v in resp.headers.items()},
                cookies={k: v.value for r in (*resp.history, resp) for k, v in r.cookies.items()},
                method_obj=method,
                executed_as=bot,
                context={'session': self, 'bot': bot},
            )
        except (ClientError, ProxyError, asyncio.TimeoutError, OSError) as e:
            raise NetworkError(method=method) from e

        start_time = time.monotonic()
        response_obj = await method.to_obj(raw_response)
        result = Response.from_raw_response(raw_response, response_obj)

        logger.debug('Parsing response of %s took %.10fs.', url, time.monotonic() - start_time)
        return result

    @staticmethod
    def resolve_locale(method: FunPayMethod[Any], bot: Bot) -> Language:
        if method.ignore_locale:
            return Language.RU
        return method.locale or bot._locale or Language.RU

    async def resolve_url(
        self, method: FunPayMethod[Any], bot: Bot, session: ClientSession
    ) -> str:
        method_url = await method.get_path(bot)
        if URL(method_url).is_absolute():
            return method_url

        if method_url.startswith('/'):
            method_url = method_url[1:]

        # TODO: temporary implementation while the new FunPay API is not stable.
        # It has no language path and takes the locale from the Accept-Language header.
        locale = Language.RU if _is_new_api(method) else self.resolve_locale(method, bot)
        url = f'{locale.url_alias}/{method_url}'

        if not session._base_url:
            return url

        return str(session._base_url.join(URL(url)))

    @property
    def proxy(self) -> str | None:
        return self._proxy
