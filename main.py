#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import random
import time
import json
import urllib.request
import urllib.parse
import urllib.error

print("=" * 60)
print("ТЕЛЕГРАМ БОТ С КАПЧЕЙ - НА ЧИСТОМ PYTHON")
print("=" * 60)

# Токен бота
TOKEN = "8074440645:AAEWtOc3hMHz1HLk9qBCxI1ihdym_sGdkUM"
API_URL = f"https://api.telegram.org/bot{TOKEN}/"

# База данных капчи
CAPTCHA = [
    ("котика", "🐱"),
    ("собаки", "🐶"), 
    ("птички", "🐦"),
    ("льва", "🦁"),
    ("тигра", "🐯"),
    ("медведя", "🐻"),
    ("панды", "🐼"),
    ("лисы", "🦊"),
    ("волка", "🐺"),
    ("енота", "🦝")
]

# Смайлы для кнопок
EMOJIS = ["🐱", "🐶", "🐦", "🦁", "🐯", "🐻", "🐼", "🦊", "🐺", "🦝", "🐵", "🐷", "🐮", "🐰"]

# Хранилище состояний
user_states = {}
last_update_id = 0

def send_telegram_request(method, params=None):
    """Отправляет запрос к Telegram API"""
    try:
        url = API_URL + method
        headers = {'Content-Type': 'application/json'}
        
        if params:
            data = json.dumps(params).encode('utf-8')
            request = urllib.request.Request(url, data=data, headers=headers, method='POST')
        else:
            request = urllib.request.Request(url)
        
        with urllib.request.urlopen(request, timeout=10) as response:
            return json.loads(response.read().decode('utf-8'))
            
    except urllib.error.URLError as e:
        print(f"Сетевая ошибка: {e}")
        return None
    except Exception as e:
        print(f"Ошибка запроса: {e}")
        return None

def send_message(chat_id, text, keyboard=None):
    """Отправляет сообщение с клавиатурой"""
    params = {
        'chat_id': chat_id,
        'text': text,
        'parse_mode': 'HTML'
    }
    
    if keyboard:
        params['reply_markup'] = keyboard
    
    return send_telegram_request('sendMessage', params)

def edit_message_text(chat_id, message_id, text):
    """Редактирует существующее сообщение"""
    params = {
        'chat_id': chat_id,
        'message_id': message_id,
        'text': text,
        'parse_mode': 'HTML'
    }
    return send_telegram_request('editMessageText', params)

def answer_callback(callback_id, text=None, show_alert=False):
    """Отвечает на callback запрос"""
    params = {'callback_query_id': callback_id}
    if text:
        params['text'] = text
    if show_alert:
        params['show_alert'] = show_alert
    
    return send_telegram_request('answerCallbackQuery', params)

def edit_message_reply_markup(chat_id, message_id):
    """Удаляет клавиатуру из сообщения"""
    params = {
        'chat_id': chat_id,
        'message_id': message_id,
        'reply_markup': {'inline_keyboard': []}
    }
    return send_telegram_request('editMessageReplyMarkup', params)

def create_inline_keyboard(buttons_data):
    """Создает inline-клавиатуру"""
    keyboard = []
    for button_text, callback_data in buttons_data:
        keyboard.append([{
            'text': button_text,
            'callback_data': callback_data
        }])
    return {'inline_keyboard': keyboard}

def process_message(message):
    """Обрабатывает текстовое сообщение"""
    chat_id = message['chat']['id']
    text = message.get('text', '').strip()
    
    if text == '/start':
        # Создаем новую капчу
        animal, correct_emoji = random.choice(CAPTCHA)
        
        # Сохраняем состояние
        user_states[chat_id] = {
            'animal': animal,
            'correct_emoji': correct_emoji
        }
        
        # Готовим кнопки
        other_emojis = [e for e in EMOJIS if e != correct_emoji]
        wrong_emojis = random.sample(other_emojis, min(2, len(other_emojis)))
        
        all_emojis = [correct_emoji] + wrong_emojis
        random.shuffle(all_emojis)
        
        # Создаем кнопки
        buttons = []
        for emoji in all_emojis:
            buttons.append((emoji, f"answer_{emoji}"))
        
        # Создаем клавиатуру
        keyboard = create_inline_keyboard(buttons)
        
        # Отправляем сообщение
        message_text = (
            f"🔐 <b>Добро пожаловать!</b>\n\n"
            f"Чтобы получить доступ к чату, пройдите проверку:\n\n"
            f"<b>Выберите изображение в виде {animal}</b> ✅\n\n"
            f"Нажмите на правильный смайл:"
        )
        
        send_message(chat_id, message_text, keyboard)
        return True
        
    elif text == '/help':
        help_text = (
            "🤖 <b>Помощь по боту</b>\n\n"
            "<b>Команды:</b>\n"
            "/start - Начать проверку\n"
            "/help - Показать это сообщение\n\n"
            "Бот показывает случайное животное и три смайла.\n"
            "Нужно выбрать правильный смайл, соответствующий животному."
        )
        send_message(chat_id, help_text)
        return True
        
    return False

def process_callback_query(callback_query):
    """Обрабатывает callback запрос"""
    chat_id = callback_query['message']['chat']['id']
    message_id = callback_query['message']['message_id']
    callback_id = callback_query['id']
    data = callback_query['data']
    
    # Извлекаем выбранный смайл
    selected_emoji = data.replace('answer_', '')
    
    # Отвечаем на callback (убираем "часики")
    answer_callback(callback_id)
    
    # Проверяем, есть ли состояние
    if chat_id not in user_states:
        edit_message_text(chat_id, message_id, "❌ Время проверки истекло. Нажмите /start")
        return
    
    user_data = user_states[chat_id]
    correct_emoji = user_data['correct_emoji']
    animal = user_data['animal']
    
    # Убираем клавиатуру
    edit_message_reply_markup(chat_id, message_id)
    
    # Проверяем ответ
    if selected_emoji == correct_emoji:
        # Правильный ответ
        response_text = (
            f"✅ <b>Вы выбрали верно!</b>\n\n"
            f"<b>Вот ваша пригласительная ссылка:</b>\n"
            f"https://t.me/+2C77CdQhCkI1YTZi\n\n"
            f"Чтобы пройти капчу еще раз, нажмите /start"
        )
    else:
        # Неправильный ответ
        response_text = (
            f"❌ <b>Вы не прошли капчу</b>\n\n"
            f"Правильный ответ был: {correct_emoji} ({animal})\n\n"
            f"Нажмите /start чтобы попробовать снова."
        )
    
    # Обновляем сообщение
    edit_message_text(chat_id, message_id, response_text)
    
    # Удаляем состояние
    if chat_id in user_states:
        del user_states[chat_id]

def get_updates():
    """Получает обновления от Telegram"""
    global last_update_id
    
    params = {'timeout': 30, 'allowed_updates': ['message', 'callback_query']}
    if last_update_id > 0:
        params['offset'] = last_update_id + 1
    
    result = send_telegram_request('getUpdates', params)
    
    if result and result.get('ok'):
        updates = result.get('result', [])
        
        for update in updates:
            last_update_id = update['update_id']
            
            if 'message' in update:
                process_message(update['message'])
            elif 'callback_query' in update:
                process_callback_query(update['callback_query'])
        
        return len(updates) > 0
    
    return False

def check_bot():
    """Проверяет доступность бота"""
    print("🔍 Проверяю токен и доступность бота...")
    
    result = send_telegram_request('getMe')
    
    if result and result.get('ok'):
        bot_info = result['result']
        print(f"✅ Бот @{bot_info['username']} доступен")
        print(f"📝 Имя бота: {bot_info.get('first_name', 'Не указано')}")
        return True
    else:
        print("❌ Ошибка: Неверный токен или проблемы с сетью")
        print("Проверьте:")
        print("1. Правильность токена")
        print("2. Наличие интернет-соединения")
        print("3. Что бот активирован в @BotFather")
        return False

def main():
    """Основная функция"""
    print("🚀 Запуск бота...")
    
    # Проверяем бота
    if not check_bot():
        input("\nНажмите Enter для выхода...")
        return
    
    print("\n" + "=" * 60)
    print("✅ Бот готов к работе!")
    print("📱 Откройте Telegram и найдите своего бота")
    print("🎯 Введите /start для начала проверки")
    print("⏹️  Для остановки нажмите Ctrl+C")
    print("=" * 60 + "\n")
    
    try:
        # Основной цикл
        while True:
            try:
                updates_received = get_updates()
                
                if not updates_received:
                    # Если обновлений нет, ждем
                    time.sleep(0.5)
                    
            except KeyboardInterrupt:
                print("\n\n🛑 Бот остановлен пользователем")
                break
            except Exception as e:
                print(f"⚠️  Ошибка в основном цикле: {e}")
                time.sleep(5)  # Ждем перед повторной попыткой
    
    except Exception as e:
        print(f"\n❌ Критическая ошибка: {e}")
    
    finally:
        print("\n" + "=" * 60)
        print("👋 Бот завершил работу")
        input("Нажмите Enter для выхода...")

if __name__ == "__main__":
    main()