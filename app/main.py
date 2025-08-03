import asyncio
import logging
import os
import base64
import json
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters.command import Command
from faststream.redis import RedisBroker
from app_settings import get_config_value
from faststream.redis.parser import BinaryMessageFormatV1
from languages import get_user_lang, set_user_lang
from i18n import t, get_langs, get_lang_name_map
import redis.asyncio as aioredis

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.getenv('BOT_TOKEN')
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

broker = RedisBroker(
    f"redis://{get_config_value('redis.host')}:{get_config_value('redis.port')}/0"
)
IMAGE_QUEUE = "image_queue"
RESULT_QUEUE = "processed_images"


async def wait_result(corr_id, timeout=15):
    redis = await aioredis.from_url(f"redis://{get_config_value('redis.host')}:{get_config_value('redis.port')}/0")
    pubsub = redis.pubsub()
    await pubsub.subscribe(RESULT_QUEUE)
    start = asyncio.get_event_loop().time()
    while (asyncio.get_event_loop().time() - start) < timeout:
        message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1)
        if message and message['type'] == 'message':
            raw_data = message['data']
            payload, headers = BinaryMessageFormatV1.parse(raw_data)
            data = json.loads(payload.decode('utf-8'))
            if data.get("corr_id") == corr_id:
                await pubsub.unsubscribe(RESULT_QUEUE)
                return data
        await asyncio.sleep(0.1)
    await pubsub.unsubscribe(RESULT_QUEUE)
    return None


async def send_image_and_wait_response(broker, image_bytes, lang, timeout=15):
    import uuid
    corr_id = str(uuid.uuid4())
    image_b64 = base64.b64encode(image_bytes).decode("ascii")
    await broker.publish(
        {"image": image_b64, "corr_id": corr_id, "lang": lang},
        IMAGE_QUEUE
    )
    return await wait_result(corr_id, timeout=timeout)


@dp.message(Command("lang"))
async def ask_lang(message: types.Message):
    lang = await get_user_lang(message.from_user.id)
    keyboard = types.ReplyKeyboardMarkup(
        keyboard=[[
            types.KeyboardButton(text=t(lang_prefix, f'lang_{lang_prefix}'))
            for lang_prefix in get_langs()
        ]],
        resize_keyboard=True
    )
    await message.answer(t("choose_lang", lang), reply_markup=keyboard)


@dp.message(F.text.in_([*get_lang_name_map().values(), *get_lang_name_map().keys()]))
async def set_lang(message: types.Message):
    logging.info(get_lang_name_map())
    lang = get_lang_name_map()[message.text.lower()]
    await set_user_lang(message.from_user.id, lang)
    await message.answer(
        t("set_lang", lang),
        reply_markup=types.ReplyKeyboardRemove()
    )


@dp.message(Command('start'))
async def cmd_start(message: types.Message):
    await set_user_lang(message.from_user.id, "ru")
    await message.answer(t("start", "ru"))


@dp.message(F.text)
async def text_message(message: types.Message):
    lang = await get_user_lang(message.from_user.id)
    await message.answer(t("only_photo", lang))


@dp.message(F.photo)
async def photo_message(message: types.Message):
    lang = await get_user_lang(message.from_user.id)

    photo = message.photo[-1]
    file_info = await bot.get_file(photo.file_id)
    file_path = file_info.file_path

    photo_bytes = await bot.download_file(file_path)
    img_bytes = photo_bytes.read()

    await message.answer(t("photo_uploaded", lang))

    result = await send_image_and_wait_response(broker, img_bytes, lang)
    if not result:
        await message.answer(t("error", lang))
        return

    text = result.get("text") or f"({t("no_text", lang)})"
    await message.answer(t("done", lang, text))


async def main():
    await broker.connect()
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())
