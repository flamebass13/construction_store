"""
Email-сервис для отправки уведомлений.
Отправляет уведомления менеджеру при поступлении новых заявок.
"""
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional
import asyncio
from concurrent.futures import ThreadPoolExecutor

from app.core.config import settings


def send_email_sync(
    to_email: str,
    subject: str,
    body: str,
    html_body: Optional[str] = None
) -> bool:
    """
    Синхронная функция отправки email через SMTP.
    
    Args:
        to_email: Email получателя
        subject: Тема письма
        body: Текстовое содержимое письма
        html_body: HTML содержимое письма (опционально)
    
    Returns:
        True если письмо отправлено успешно, иначе False
    """
    try:
        # Создаем сообщение
        msg = MIMEMultipart("alternative")
        msg["From"] = settings.SMTP_USER
        msg["To"] = to_email
        msg["Subject"] = subject
        
        # Добавляем текстовую версию
        msg.attach(MIMEText(body, "plain", "utf-8"))
        
        # Добавляем HTML версию если есть
        if html_body:
            msg.attach(MIMEText(html_body, "html", "utf-8"))
        
        # Подключаемся к SMTP серверу
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.starttls()  # Включаем TLS
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(settings.SMTP_USER, to_email, msg.as_string())
        
        print(f"Email успешно отправлен на {to_email}")
        return True
    
    except Exception as e:
        print(f"Ошибка отправки email: {e}")
        return False


async def send_email(
    to_email: str,
    subject: str,
    body: str,
    html_body: Optional[str] = None
) -> bool:
    """
    Асинхронная обертка для отправки email.
    Выполняет отправку в отдельном потоке, чтобы не блокировать основной цикл.
    
    Args:
        to_email: Email получателя
        subject: Тема письма
        body: Текстовое содержимое письма
        html_body: HTML содержимое письма (опционально)
    
    Returns:
        True если письмо отправлено успешно, иначе False
    """
    loop = asyncio.get_event_loop()
    
    with ThreadPoolExecutor() as pool:
        result = await loop.run_in_executor(
            pool,
            send_email_sync,
            to_email,
            subject,
            body,
            html_body
        )
    
    return result


async def send_lead_notification(
    lead_name: str,
    lead_phone: str,
    product_name: Optional[str] = None
) -> bool:
    """
    Отправить уведомление менеджеру о новой заявке.
    
    Args:
        lead_name: Имя клиента
        lead_phone: Телефон клиента
        product_name: Название товара (опционально)
    
    Returns:
        True если уведомление отправлено успешно
    """
    subject = f"Новая заявка с сайта {settings.APP_NAME}"
    
    # Текстовая версия
    body = f"""
Новая заявка с сайта {settings.APP_NAME}!

Имя клиента: {lead_name}
Телефон: {lead_phone}
"""
    
    if product_name:
        body += f"Интересующий товар: {product_name}\n"
    
    body += """
Пожалуйста, свяжитесь с клиентом в ближайшее время.

---
Это автоматическое уведомление. Не отвечайте на этот email.
"""
    
    # HTML версия
    html_body = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
</head>
<body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #1A374D 0%, #2C5364 100%); color: white; padding: 30px; border-radius: 10px 10px 0 0; text-align: center;">
        <h1 style="margin: 0;">🆕 Новая заявка</h1>
        <p style="margin: 10px 0 0 0; opacity: 0.9;">{settings.APP_NAME}</p>
    </div>
    
    <div style="background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; border: 1px solid #eee; border-top: none;">
        <table style="width: 100%; border-collapse: collapse;">
            <tr>
                <td style="padding: 15px 0; border-bottom: 1px solid #eee;">
                    <strong style="color: #1A374D;">👤 Имя клиента:</strong>
                </td>
                <td style="padding: 15px 0; border-bottom: 1px solid #eee;">
                    {lead_name}
                </td>
            </tr>
            <tr>
                <td style="padding: 15px 0; border-bottom: 1px solid #eee;">
                    <strong style="color: #1A374D;">📞 Телефон:</strong>
                </td>
                <td style="padding: 15px 0; border-bottom: 1px solid #eee;">
                    <a href="tel:{lead_phone}" style="color: #FF6B00; text-decoration: none; font-weight: bold;">{lead_phone}</a>
                </td>
            </tr>
            {"<tr><td style='padding: 15px 0; border-bottom: 1px solid #eee;'><strong style='color: #1A374D;'>📦 Товар:</strong></td><td style='padding: 15px 0; border-bottom: 1px solid #eee;'>" + product_name + "</td></tr>" if product_name else ""}
        </table>
        
        <div style="margin-top: 30px; padding: 20px; background: #fff3cd; border-radius: 8px; border-left: 4px solid #FF6B00;">
            <p style="margin: 0; color: #856404;">
                ⚡ Пожалуйста, свяжитесь с клиентом в ближайшее время!
            </p>
        </div>
    </div>
    
    <div style="text-align: center; padding: 20px; color: #999; font-size: 12px;">
        <p>Это автоматическое уведомление. Не отвечайте на этот email.</p>
    </div>
</body>
</html>
"""
    
    return await send_email(
        to_email=settings.MANAGER_EMAIL,
        subject=subject,
        body=body,
        html_body=html_body
    )


async def send_test_email(to_email: str) -> bool:
    """
    Отправить тестовое письмо для проверки настроек SMTP.
    
    Args:
        to_email: Email для тестовой отправки
    
    Returns:
        True если тестовое письмо отправлено успешно
    """
    subject = f"Тестовое письмо от {settings.APP_NAME}"
    body = f"""
Это тестовое письмо для проверки настроек SMTP.

Если вы получили это письмо, значит настройки email работают корректно.

С уважением,
Команда {settings.APP_NAME}
"""
    
    html_body = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
</head>
<body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: #1A374D; color: white; padding: 30px; border-radius: 10px 10px 0 0; text-align: center;">
        <h1 style="margin: 0;">✅ Тестовое письмо</h1>
    </div>
    
    <div style="background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px;">
        <p>Это тестовое письмо для проверки настроек SMTP.</p>
        <p>Если вы получили это письмо, значит настройки email работают корректно.</p>
        <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
        <p style="color: #666; font-size: 14px;">С уважением,<br>Команда {settings.APP_NAME}</p>
    </div>
</body>
</html>
"""
    
    return await send_email(
        to_email=to_email,
        subject=subject,
        body=body,
        html_body=html_body
    )
