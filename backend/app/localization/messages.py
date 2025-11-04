"""
Localization messages for Pain Telehealth system
Supports EN and PT languages as per implementation requirements
"""

MESSAGES = {
    "en": {
        # Greeting messages
        "greeting": "Hi! I'm here to support you in understanding your pain. You're not alone in this.",
        
        # Safety messages
        "safety_medical": "I'm really glad you told me this. What you're describing can sometimes be a sign that medical help is needed quickly. I'm not able to evaluate emergencies, but I strongly recommend that you **contact a healthcare provider or emergency services right away**.\n\nIf you can, **please reach out to someone nearby** who can help you get care.",
        "safety_emotional": "You deserve support and safety. If you can, please reach out to a trusted person right now. You can also contact emergency services or a local crisis line for help.",
        
        # Progress messages
        "progress_early": "You're doing great, thank you for this information.",
        "progress_halfway": "We're halfway there — just a couple more quick steps.",
        "progress_almost": "We're almost done — you're doing great!",
        
        # Question messages for Sequence 1: Cause & Spread
        "q_location": "Where do you feel the pain the most?",
        "q_onset": "Did the pain begin after an injury, or did it develop gradually?",
        "q_duration": "About how long has this pain been going on?",
        "q_spread": "Does the pain stay in one place, or does it spread to other areas?",
        "q_quality": "How does it feel when it travels?",
        
        # Question messages for Sequence 2: Hypersensitivity
        "q_allodynia": "Are gentle touches or soft surfaces more painful than they should be?",
        "q_hyperalgesia": "Do normally painful stimuli seem even worse?",
        "q_sensory": "Do you feel any unusual sensations like tingling, numbness, or burning?",
        
        # Question messages for Sequence 3: Modulators
        "q_stress": "Do stress or poor sleep make flare-ups worse?",
        "q_sleep": "Does poor sleep affect your pain levels?",
        "q_triggers": "What usually triggers or worsens your pain?",
        "q_relief": "Is there anything that makes the pain feel even a little better?",
        
        # Empathy messages
        "empathy_general": "Thank you for sharing that — you're helping me understand your experience really well.",
        "empathy_difficult": "That must be really difficult to deal with.",
        "empathy_exhausting": "That must be exhausting — your system is trying very hard to protect you.",
        "empathy_frustrating": "That can mean the nerves are involved — that must be frustrating.",
        
        # Educational insights
        "insight_spread": "When pain spreads, it can indicate that nerves are involved in the process.",
        "insight_quality": "The way pain feels helps us understand what type of process is happening in your body.",
        "insight_sensitization": "Your nervous system may be more sensitive, which is a protective response from the body.",
        "insight_modulation": "Stress and sleep directly affect how our nervous system processes pain.",
        "insight_chronicity": "Long-lasting pain can change how your body processes pain signals.",
        
        # Profile generation
        "profile_complete": "✅ **YOUR PAIN PROFILE HAS BEEN GENERATED!**",
        "profile_summary": "Here is a summary of your profile:",
        "profile_pattern": "Pain Pattern",
        "profile_sensitivity": "Hypersensitivity",
        "profile_modulators": "Modulating Factors",
        "profile_hypothesis": "Pain Driver Hypothesis",
        "profile_consent": "Would you like to learn more about pain management strategies based on your profile?",
        
        # Error messages
        "error_general": "I'm sorry, something went wrong. Let's start over.",
        "error_safety": "For your safety, I recommend you seek immediate medical attention.",
        
        # Transition messages
        "transition_seq2": "I understand. Now I'll ask some questions to better understand the type of pain.",
        "transition_seq3": "Great! Now I'll ask some questions about your habits and routines.",
        "transition_profile": "Thank you for all this information. Let me generate your pain profile now."
    },
    
    "pt": {
        # Greeting messages
        "greeting": "Olá! Estou aqui para apoiar você a entender sua dor. Você não está sozinho nisso.",
        
        # Safety messages
        "safety_medical": "Fico muito feliz que você me contou isso. O que você está descrevendo pode ser um sinal de que ajuda médica é necessária rapidamente. Não posso avaliar emergências, mas recomendo fortemente que você **entre em contato com um profissional de saúde ou serviços de emergência imediatamente**.\n\nSe puder, **por favor, procure alguém próximo** que possa ajudá-lo a obter atendimento.",
        "safety_emotional": "Você merece apoio e segurança. Se puder, por favor procure uma pessoa de confiança agora mesmo. Você também pode entrar em contato com serviços de emergência ou uma linha de crise local para obter ajuda.",
        
        # Progress messages
        "progress_early": "Você está indo muito bem, obrigado por essas informações.",
        "progress_halfway": "Estamos na metade — só mais algumas perguntas rápidas.",
        "progress_almost": "Estamos quase terminando — você está sendo ótimo!",
        
        # Question messages for Sequence 1: Cause & Spread
        "q_location": "Onde você sente a dor com mais intensidade?",
        "q_onset": "A dor começou após uma lesão, ou se desenvolveu gradualmente?",
        "q_duration": "Há quanto tempo você tem essa dor?",
        "q_spread": "A dor fica em um lugar, ou se espalha para outras áreas?",
        "q_quality": "Como é a sensação quando dói?",
        
        # Question messages for Sequence 2: Hypersensitivity
        "q_allodynia": "Toques suaves ou superfícies macias são mais dolorosos do que deveriam?",
        "q_hyperalgesia": "Estímulos normalmente dolorosos parecem ainda piores?",
        "q_sensory": "Você sente sensações incomuns como formigamento, dormência ou queimação?",
        
        # Question messages for Sequence 3: Modulators
        "q_stress": "Estresse ou sono ruim pioram as crises?",
        "q_sleep": "Sono ruim afeta seus níveis de dor?",
        "q_triggers": "O que geralmente desencadeia ou piora sua dor?",
        "q_relief": "Existe algo que faça a dor melhorar, mesmo que um pouco?",
        
        # Empathy messages
        "empathy_general": "Obrigado por compartilhar isso — você está me ajudando a entender sua experiência muito bem.",
        "empathy_difficult": "Isso deve ser realmente difícil de lidar.",
        "empathy_exhausting": "Isso deve ser exaustivo — seu sistema está tentando muito proteger você.",
        "empathy_frustrating": "Isso pode significar que os nervos estão envolvidos — deve ser frustrante.",
        
        # Educational insights
        "insight_spread": "Quando a dor se espalha, pode indicar que os nervos estão envolvidos no processo.",
        "insight_quality": "A forma como a dor se sente nos ajuda a entender que tipo de processo está acontecendo no seu corpo.",
        "insight_sensitization": "Seu sistema nervoso pode estar mais sensível, o que é uma resposta protetora do corpo.",
        "insight_modulation": "Estresse e sono afetam diretamente como nosso sistema nervoso processa a dor.",
        "insight_chronicity": "Dor de longa duração pode mudar como seu corpo processa sinais de dor.",
        
        # Profile generation
        "profile_complete": "✅ **SEU PERFIL DE DOR FOI GERADO!**",
        "profile_summary": "Aqui está um resumo do seu perfil:",
        "profile_pattern": "Padrão de Dor",
        "profile_sensitivity": "Hipersensibilidade",
        "profile_modulators": "Fatores Moduladores",
        "profile_hypothesis": "Hipótese do Mecanismo da Dor",
        "profile_consent": "Gostaria de aprender mais sobre estratégias de manejo da dor baseadas no seu perfil?",
        
        # Error messages
        "error_general": "Desculpe, algo deu errado. Vamos começar de novo.",
        "error_safety": "Para sua segurança, recomendo que procure atendimento médico imediato.",
        
        # Transition messages
        "transition_seq2": "Entendo. Agora vou fazer algumas perguntas para entender melhor o tipo de dor.",
        "transition_seq3": "Ótimo! Agora vou perguntar sobre seus hábitos e rotinas.",
        "transition_profile": "Obrigado por todas essas informações. Vou gerar seu perfil de dor agora."
    }
}


def get_message(key: str, language: str = "pt") -> str:
    """
    Get a localized message by key and language
    
    Args:
        key: Message key
        language: Language code ('en' or 'pt')
    
    Returns:
        Localized message string
    """
    lang_messages = MESSAGES.get(language, MESSAGES["pt"])
    return lang_messages.get(key, MESSAGES["en"].get(key, f"[Missing: {key}]"))


def get_quick_reply_text(quick_reply_id: str, language: str = "pt") -> str:
    """
    Get localized quick reply text
    
    Args:
        quick_reply_id: Quick reply identifier
        language: Language code
    
    Returns:
        Localized quick reply text
    """
    quick_replies = {
        "en": {
            # Location options
            "lower_back": "Lower back",
            "neck": "Neck", 
            "shoulder": "Shoulder",
            "legs": "Legs",
            "arms": "Arms/Hands",
            "head": "Head/Face",
            "whole_body": "Whole body",
            "other_area": "Other area",
            
            # Onset options
            "injury": "Injury",
            "gradual": "Gradual",
            
            # Duration options
            "lt_1w": "Less than a week",
            "1_4w": "1-4 weeks",
            "1_3m": "1-3 months",
            "gt_3m": "More than 3 months",
            "episodic": "It comes and goes",
            
            # Spread options
            "one_place": "Stays in one place",
            "spreads_hip": "Spreads to hip",
            "down_one_leg": "Down one leg",
            "down_both_legs": "Down both legs",
            "moves_around": "Moves around the body",
            
            # Quality options
            "burning": "Burning",
            "sharp": "Sharp/shooting",
            "tingling": "Tingling",
            "numbness": "Numbness",
            "pressure": "Pressure/tightness",
            "aching": "Aching/stiffness",
            "electric": "Electric-like",
            "mixed": "Mix of these",
            
            # Sensitivity options
            "yes_sensitive": "Yes, very sensitive",
            "sometimes": "Sometimes",
            "no": "No",
            "varies": "It varies",
            
            # Modulator options
            "stress_only": "Stress only",
            "sleep_only": "Poor sleep only",
            "both": "Both",
            "neither": "Neither",
            
            # Relief options
            "heat": "Heat",
            "rest": "Rest",
            "movement": "Gentle movement",
            "nothing": "Nothing helps",
            
            # Common options
            "not_sure": "Not sure",
            "explain": "What does this mean?",
            "skip": "I'd like to skip this",
            
            # Safety options
            "call_emergency": "Call emergency services",
            "contact_doctor": "I can contact my doctor",
            "have_help": "I have help nearby",
            "crisis_resources": "Show local crisis resources",
            "confused": "I'm confused / need help"
        },
        
        "pt": {
            # Location options
            "lower_back": "Lombar",
            "neck": "Pescoço",
            "shoulder": "Ombro",
            "legs": "Pernas",
            "arms": "Braços/Mãos",
            "head": "Cabeça/Rosto",
            "whole_body": "Corpo todo",
            "other_area": "Outra área",
            
            # Onset options
            "injury": "Lesão",
            "gradual": "Gradual",
            
            # Duration options
            "lt_1w": "Menos de uma semana",
            "1_4w": "1-4 semanas",
            "1_3m": "1-3 meses",
            "gt_3m": "Mais de 3 meses",
            "episodic": "Vai e volta",
            
            # Spread options
            "one_place": "Fica em um lugar",
            "spreads_hip": "Espalha para o quadril",
            "down_one_leg": "Desce por uma perna",
            "down_both_legs": "Desce pelas duas pernas",
            "moves_around": "Move-se pelo corpo",
            
            # Quality options
            "burning": "Queimação",
            "sharp": "Aguda/Pontada",
            "tingling": "Formigamento",
            "numbness": "Dormência",
            "pressure": "Pressão/Aperto",
            "aching": "Dor/Rigidez",
            "electric": "Tipo elétrico",
            "mixed": "Mistura desses",
            
            # Sensitivity options
            "yes_sensitive": "Sim, muito sensível",
            "sometimes": "Às vezes",
            "no": "Não",
            "varies": "Varia",
            
            # Modulator options
            "stress_only": "Apenas estresse",
            "sleep_only": "Apenas sono ruim",
            "both": "Ambos",
            "neither": "Nenhum",
            
            # Relief options
            "heat": "Calor",
            "rest": "Descanso",
            "movement": "Movimento leve",
            "nothing": "Nada ajuda",
            
            # Common options
            "not_sure": "Não tenho certeza",
            "explain": "O que isso significa?",
            "skip": "Gostaria de pular isso",
            
            # Safety options
            "call_emergency": "Ligar para emergência",
            "contact_doctor": "Posso contatar meu médico",
            "have_help": "Tenho ajuda por perto",
            "crisis_resources": "Mostrar recursos de crise",
            "confused": "Estou confuso / preciso de ajuda"
        }
    }
    
    lang_replies = quick_replies.get(language, quick_replies["pt"])
    return lang_replies.get(quick_reply_id, quick_reply_id)


__all__ = ["MESSAGES", "get_message", "get_quick_reply_text"]
