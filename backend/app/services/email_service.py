import resend
from typing import Optional
from app.core.config import settings


resend.api_key = settings.resend_api_key


def send_otp_email(email: str, otp_code: str, language: str = "pt") -> bool:
    try:
        if language == "pt":
            subject = "Seu código de verificação - Pain Telehealth"
            html_content = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
                <style>
                    body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                    .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                    .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
                    .content {{ background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; }}
                    .otp-code {{ font-size: 32px; font-weight: bold; letter-spacing: 8px; color: #667eea; text-align: center; padding: 20px; background: white; border-radius: 8px; margin: 20px 0; }}
                    .footer {{ text-align: center; margin-top: 20px; font-size: 12px; color: #666; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h1>🔐 Código de Verificação</h1>
                    </div>
                    <div class="content">
                        <p>Olá!</p>
                        <p>Use o código abaixo para verificar seu email e acessar o Pain Telehealth:</p>
                        <div class="otp-code">{otp_code}</div>
                        <p><strong>Este código expira em {settings.otp_expiry_minutes} minutos.</strong></p>
                        <p>Se você não solicitou este código, ignore este email.</p>
                        <div class="footer">
                            <p>Pain Telehealth - Cuidado Inteligente para Dor Crônica</p>
                        </div>
                    </div>
                </div>
            </body>
            </html>
            """
        else:
            subject = "Your verification code - Pain Telehealth"
            html_content = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
                <style>
                    body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                    .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                    .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
                    .content {{ background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; }}
                    .otp-code {{ font-size: 32px; font-weight: bold; letter-spacing: 8px; color: #667eea; text-align: center; padding: 20px; background: white; border-radius: 8px; margin: 20px 0; }}
                    .footer {{ text-align: center; margin-top: 20px; font-size: 12px; color: #666; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h1>🔐 Verification Code</h1>
                    </div>
                    <div class="content">
                        <p>Hello!</p>
                        <p>Use the code below to verify your email and access Pain Telehealth:</p>
                        <div class="otp-code">{otp_code}</div>
                        <p><strong>This code expires in {settings.otp_expiry_minutes} minutes.</strong></p>
                        <p>If you didn't request this code, please ignore this email.</p>
                        <div class="footer">
                            <p>Pain Telehealth - Intelligent Care for Chronic Pain</p>
                        </div>
                    </div>
                </div>
            </body>
            </html>
            """
        
        params = {
            "from": settings.resend_from_email,
            "to": [email],
            "subject": subject,
            "html": html_content
        }
        
        response = resend.Emails.send(params)
        
        print(f"✅ OTP email sent to {email} (ID: {response.get('id')})")
        return True
        
    except Exception as e:
        print(f"❌ Failed to send OTP email to {email}: {e}")
        return False


def send_welcome_email(email: str, language: str = "pt") -> bool:
    try:
        if language == "pt":
            subject = "Bem-vindo ao Pain Telehealth! 🎉"
            html_content = """
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
                <style>
                    body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; }
                    .container { max-width: 600px; margin: 0 auto; padding: 20px; }
                    .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }
                    .content { background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; }
                    .feature { padding: 15px; margin: 10px 0; background: white; border-radius: 8px; }
                    .footer { text-align: center; margin-top: 20px; font-size: 12px; color: #666; }
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h1>🎉 Bem-vindo!</h1>
                    </div>
                    <div class="content">
                        <p>Olá!</p>
                        <p>Seu email foi verificado com sucesso. Estamos felizes em tê-lo(a) conosco!</p>
                        
                        <h3>O que você pode fazer:</h3>
                        <div class="feature">
                            <strong>💬 Conversar sobre sua dor</strong><br>
                            Compartilhe seus sintomas e receba orientações personalizadas
                        </div>
                        <div class="feature">
                            <strong>📊 Acompanhar seu progresso</strong><br>
                            Monitore sua jornada de tratamento
                        </div>
                        <div class="feature">
                            <strong>🎯 Definir metas SMART</strong><br>
                            Crie objetivos alcançáveis para seu bem-estar
                        </div>
                        
                        <p>Comece agora mesmo conversando com nosso assistente inteligente!</p>
                        
                        <div class="footer">
                            <p>Pain Telehealth - Cuidado Inteligente para Dor Crônica</p>
                        </div>
                    </div>
                </div>
            </body>
            </html>
            """
        else:
            subject = "Welcome to Pain Telehealth! 🎉"
            html_content = """
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
                <style>
                    body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; }
                    .container { max-width: 600px; margin: 0 auto; padding: 20px; }
                    .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }
                    .content { background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; }
                    .feature { padding: 15px; margin: 10px 0; background: white; border-radius: 8px; }
                    .footer { text-align: center; margin-top: 20px; font-size: 12px; color: #666; }
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h1>🎉 Welcome!</h1>
                    </div>
                    <div class="content">
                        <p>Hello!</p>
                        <p>Your email has been successfully verified. We're excited to have you with us!</p>
                        
                        <h3>What you can do:</h3>
                        <div class="feature">
                            <strong>💬 Talk about your pain</strong><br>
                            Share your symptoms and receive personalized guidance
                        </div>
                        <div class="feature">
                            <strong>📊 Track your progress</strong><br>
                            Monitor your treatment journey
                        </div>
                        <div class="feature">
                            <strong>🎯 Set SMART goals</strong><br>
                            Create achievable objectives for your wellbeing
                        </div>
                        
                        <p>Start now by chatting with our intelligent assistant!</p>
                        
                        <div class="footer">
                            <p>Pain Telehealth - Intelligent Care for Chronic Pain</p>
                        </div>
                    </div>
                </div>
            </body>
            </html>
            """
        
        params = {
            "from": settings.resend_from_email,
            "to": [email],
            "subject": subject,
            "html": html_content
        }
        
        response = resend.Emails.send(params)
        
        print(f"✅ Welcome email sent to {email} (ID: {response.get('id')})")
        return True
        
    except Exception as e:
        print(f"❌ Failed to send welcome email to {email}: {e}")
        return False


def send_custom_email(
    email: str,
    subject: str,
    html_content: str,
    from_email: Optional[str] = None
) -> bool:

    try:
        params = {
            "from": from_email or settings.resend_from_email,
            "to": [email],
            "subject": subject,
            "html": html_content
        }
        
        response = resend.Emails.send(params)
        
        print(f"✅ Custom email sent to {email} (ID: {response.get('id')})")
        return True
        
    except Exception as e:
        print(f"❌ Failed to send custom email to {email}: {e}")
        return False

