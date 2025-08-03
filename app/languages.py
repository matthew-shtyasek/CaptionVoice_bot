import redis.asyncio as aioredis

from app_settings import get_config_value


async def get_user_lang(user_id):
    redis = await aioredis.from_url(f"redis://{get_config_value('redis.host')}:{get_config_value('redis.port')}/0")
    lang = await redis.get(f"user_lang:{user_id}")
    return lang.decode() if lang else "ru"


async def set_user_lang(user_id, lang):
    redis = await aioredis.from_url(f"redis://{get_config_value('redis.host')}:{get_config_value('redis.port')}/0")
    await redis.set(f"user_lang:{user_id}", lang)