from typing import Dict, List, Tuple, Optional, Any
from app.services.decision_tree import get_decision_tree_engine
from app.services.iasp_scoring_engine import get_iasp_engine
from app.services.pain_profile_generator import get_profile_generator
from app.services.treatment_recommender import get_treatment_recommender


class CompletePainAssessment:
    def __init__(self):
        self.dt_engine = None
        self.iasp_engine = None
        self.profile_generator = None
        self.treatment_recommender = None

        self.current_stage = "initial"
        self.conversation_state = {}
        self.assessment_complete = False

    def start_new_assessment(self, language: str = "pt") -> Dict[str, Any]:
        self.dt_engine = get_decision_tree_engine()
        self.iasp_engine = get_iasp_engine()
        self.profile_generator = get_profile_generator()
        self.conversation_state = {
            "language": language,
            "stage": "initial",
            "dt_scores": {},
            "iasp_scores": {},
            "red_flags_detected": [],
            "critical_flags_detected": [],
            "user_answers": {},
            "questions_asked": 0,
            "assessment_complete": False,
        }

        if language == "pt":
            initial_message = """
                Olá! Vou ajudá-lo a entender melhor seu perfil de dor.

                Para começar, gostaria de saber: **quais são suas principais queixas de dor?**

                Pode me contar onde dói, há quanto tempo, e como isso afeta seu dia a dia.
                """
        else:
            initial_message = """
                Hello! I'll help you better understand your pain profile.

                To start, I'd like to know: **what are your main pain complaints?**

                Tell me where it hurts, how long you've had it, and how it affects your daily life.
                """

        return {
            "message": initial_message.strip(),
            "state": self.conversation_state,
            "requires_input": True,
        }

    def process_user_message(
        self, user_message: str, conversation_state: Optional[Dict] = None
    ) -> Dict[str, Any]:
        if conversation_state:
            self.conversation_state = conversation_state
            self.current_stage = conversation_state.get("stage", "initial")

        language = self.conversation_state.get("language", "pt")

        if self.current_stage == "initial":
            return self._handle_initial_triage(user_message, language)

        red_flag_response = self._check_red_flags_interrupt(user_message, language)
        if red_flag_response:
            return red_flag_response

        if self.current_stage == "iasp_layer1":
            return self._handle_iasp_layer1(user_message, language)

        if self.current_stage == "iasp_deep_dive":
            return self._handle_iasp_deep_dive(user_message, language)

        if self.current_stage == "decision_tree":
            return self._handle_decision_tree(user_message, language)

        if self.current_stage == "generate_profile":
            return self._generate_final_profile(language)

        if self.current_stage == "followup":
            return self._handle_followup(user_message, language)

        return {
            "message": (
                "Desculpe, ocorreu um erro. Vamos recomeçar."
                if language == "pt"
                else "Sorry, an error occurred. Let's start over."
            ),
            "state": self.conversation_state,
            "requires_input": True,
        }

    def _handle_initial_triage(
        self, user_message: str, language: str
    ) -> Dict[str, Any]:
        dt_scores = self.dt_engine.score_initial_triage(user_message)
        self.conversation_state["dt_scores"] = dt_scores

        top_categories = self.dt_engine.get_top_categories(3)
        self.conversation_state["top_dt_categories"] = top_categories

        if not top_categories or top_categories[0][1] == 0:
            if language == "pt":
                message = """
                    Obrigado por compartilhar. Para entender melhor, pode me dizer:

                    **Onde exatamente é a dor?** (por exemplo: costas, cabeça, pernas, etc.)
                    """
            else:
                message = """
                    Thank you for sharing. To better understand, can you tell me:

                    **Where exactly is the pain?** (e.g., back, head, legs, etc.)
                    """

            return {
                "message": message.strip(),
                "state": self.conversation_state,
                "requires_input": True,
            }

        self.conversation_state["stage"] = "iasp_layer1"
        self.conversation_state["iasp_question_index"] = 0
        self.current_stage = "iasp_layer1"

        hook_questions = self.iasp_engine.get_layer1_hook_questions(language)
        if hook_questions:
            first_q = hook_questions[0]
            self.conversation_state["current_question"] = first_q
            self.conversation_state["questions_asked"] += 1

            if language == "pt":
                message = f"Entendi. Agora vou fazer algumas perguntas para entender melhor o tipo de dor.\n\n**{first_q['text']}**"
            else:
                message = f"I understand. Now I'll ask some questions to better understand the type of pain.\n\n**{first_q['text']}**"

            return {
                "message": message,
                "state": self.conversation_state,
                "requires_input": True,
            }

        return self._move_to_decision_tree(language)

    def _check_red_flags_interrupt(
        self, user_message: str, language: str
    ) -> Optional[Dict[str, Any]]:
        dt_red_flags = self.dt_engine.check_red_flags(user_message)

        if dt_red_flags:
            self.conversation_state["red_flags_detected"].extend(dt_red_flags)
            self.conversation_state["stage"] = "emergency_referral"
            self.current_stage = "emergency_referral"

            if language == "pt":
                message = f"""
                    ⚠️ **ATENÇÃO: AVALIAÇÃO MÉDICA NECESSÁRIA**

                    Você mencionou sintomas que requerem atenção médica IMEDIATA:

                    {chr(10).join(['- ' + flag['flag'] for flag in dt_red_flags])}

                    **Por favor, procure atendimento médico o mais breve possível.**

                    Estes sinais podem indicar condições que precisam de avaliação e tratamento urgente. Não ignore estes sintomas.

                    Deseja que eu continue com o perfil de dor para informação complementar?
                    """
            else:
                message = f"""
                    ⚠️ **ATTENTION: MEDICAL EVALUATION REQUIRED**

                    You mentioned symptoms that require IMMEDIATE medical attention:

                    {chr(10).join(['- ' + flag['flag'] for flag in dt_red_flags])}

                    **Please seek medical care as soon as possible.**

                    These signs may indicate conditions that need urgent evaluation and treatment. Do not ignore these symptoms.

                    Would you like me to continue with the pain profile for additional information?
                    """

            return {
                "message": message.strip(),
                "state": self.conversation_state,
                "requires_input": True,
                "alert_type": "emergency",
            }

        return None

    def _handle_iasp_layer1(self, user_message: str, language: str) -> Dict[str, Any]:
        current_q = self.conversation_state.get("current_question")
        if current_q:
            result = self.iasp_engine.process_answer(
                current_q["question_id"], user_message, current_q
            )

            self.conversation_state["user_answers"][
                current_q["question_id"]
            ] = user_message

            if result.get("flags_triggered"):
                for flag in result["flags_triggered"]:
                    if flag["type"] == "critical":
                        self.conversation_state["critical_flags_detected"].append(flag)

        self.conversation_state["iasp_scores"] = self.iasp_engine.get_current_scores()

        strategy = self.iasp_engine.get_next_question_strategy()

        if strategy["stage"] == "deep_dive":
            self.conversation_state["stage"] = "iasp_deep_dive"
            self.current_stage = "iasp_deep_dive"
            return self._handle_iasp_deep_dive(
                None, language
            )  # Get first deep dive question

        elif strategy["stage"] == "layer_1_triage":
            next_q = strategy["next_question"]
            self.conversation_state["current_question"] = next_q
            self.conversation_state["questions_asked"] += 1

            return {
                "message": next_q["text"],
                "state": self.conversation_state,
                "requires_input": True,
            }

        else:
            return self._move_to_decision_tree(language)

    def _handle_iasp_deep_dive(
        self, user_message: Optional[str], language: str
    ) -> Dict[str, Any]:
        if user_message:
            current_q = self.conversation_state.get("current_question")
            if current_q:
                self.iasp_engine.process_answer(
                    current_q["question_id"], user_message, current_q
                )
                self.conversation_state["user_answers"][
                    current_q["question_id"]
                ] = user_message

        self.conversation_state["iasp_scores"] = self.iasp_engine.get_current_scores()

        strategy = self.iasp_engine.get_next_question_strategy()

        if strategy["stage"] == "deep_dive" and strategy["next_question"]:
            next_q = strategy["next_question"]
            self.conversation_state["current_question"] = next_q
            self.conversation_state["questions_asked"] += 1

            return {
                "message": next_q["text"],
                "state": self.conversation_state,
                "requires_input": True,
            }

        else:
            return self._move_to_decision_tree(language)

    def _move_to_decision_tree(self, language: str) -> Dict[str, Any]:
        self.conversation_state["stage"] = "decision_tree"
        self.current_stage = "decision_tree"

        top_categories = self.dt_engine.get_top_categories(1)
        if not top_categories:
            return self._generate_final_profile(language)

        top_category_id = top_categories[0][0]
        self.conversation_state["current_dt_category"] = top_category_id

        next_q = self.dt_engine.get_next_question(top_category_id)

        if next_q:
            self.conversation_state["current_question"] = next_q
            self.conversation_state["questions_asked"] += 1

            if language == "pt":
                transition = "Ótimo! Agora vou fazer mais algumas perguntas sobre seus hábitos e rotinas.\n\n"
            else:
                transition = "Great! Now I'll ask some questions about your habits and routines.\n\n"

            return {
                "message": (
                    transition + next_q["text_pt"]
                    if language == "pt"
                    else transition + next_q.get("text_en", next_q["text_pt"])
                ),
                "state": self.conversation_state,
                "requires_input": True,
            }

        return self._generate_final_profile(language)

    def _handle_decision_tree(self, user_message: str, language: str) -> Dict[str, Any]:
        current_q = self.conversation_state.get("current_question")
        current_category = self.conversation_state.get("current_dt_category")

        if current_q and current_category:
            self.dt_engine.process_answer(
                current_category, current_q["id"], user_message
            )
            self.conversation_state["user_answers"][current_q["id"]] = user_message

        self.conversation_state["dt_scores"] = dict(self.dt_engine.category_scores)

        flow = self.dt_engine.get_conversation_flow()

        if flow["action"] == "continue_questions" and flow.get("next_question"):
            next_q = flow["next_question"]
            self.conversation_state["current_question"] = next_q
            self.conversation_state["current_dt_category"] = flow.get(
                "category", current_category
            )
            self.conversation_state["questions_asked"] += 1

            return {
                "message": (
                    next_q["text_pt"]
                    if language == "pt"
                    else next_q.get("text_en", next_q["text_pt"])
                ),
                "state": self.conversation_state,
                "requires_input": True,
            }

        else:
            return self._generate_final_profile(language)

    def _generate_final_profile(self, language: str) -> Dict[str, Any]:
        self.conversation_state["stage"] = "generate_profile"
        self.current_stage = "generate_profile"

        dt_assessment = self.dt_engine.generate_assessment_summary()
        iasp_assessment = self.iasp_engine.generate_iasp_assessment(language)

        profile = self.profile_generator.generate_profile(
            dt_assessment,
            iasp_assessment,
            self.conversation_state["user_answers"],
            language,
        )

        self.conversation_state["pain_profile"] = profile
        self.conversation_state["assessment_complete"] = True
        self.assessment_complete = True

        message = self._format_profile_message(profile, language)

        self.conversation_state["stage"] = "followup"
        self.current_stage = "followup"

        return {
            "message": message,
            "state": self.conversation_state,
            "requires_input": True,
            "profile": profile,
            "assessment_complete": True,
        }

    def _format_profile_message(self, profile: Dict, language: str) -> str:
        sections = profile.get("sections", {})

        if language == "pt":
            message = """
                ✅ **SEU PERFIL DE DOR FOI GERADO!**

                Aqui está um resumo do seu perfil:

                ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

                """
        else:
            message = """
                ✅ **YOUR PAIN PROFILE HAS BEEN GENERATED!**

                Here is a summary of your profile:

                ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

                """

        sec1 = sections.get("section_1_pain_pattern", {})
        message += f"**{sec1.get('title', '')}**\n"
        message += f"{sec1.get('content', '')}\n\n"
        message += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"

        sec2 = sections.get("section_2_mechanism", {})
        message += f"**{sec2.get('title', '')}**\n"
        message += f"{sec2.get('content', '')}\n\n"
        message += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"

        sec4 = sections.get("section_4_treatment", {})
        message += f"**{sec4.get('title', '')}**\n"

        always_treatments = sec4.get("always_treatments", [])
        for i, treatment in enumerate(always_treatments[:3], 1):
            message += (
                f"\n{i}. **{treatment['name']}**\n   {treatment['description']}\n"
            )

        message += "\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"

        sec5 = sections.get("section_5_caution", {})
        message += f"**{sec5.get('title', '')}**\n"
        message += f"{sec5.get('content', '')}\n\n"

        if language == "pt":
            message += """
                ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

                📊 **Próximos Passos:**
                1. Revisar o perfil completo (disponível para download)
                2. Explorar as estratégias de tratamento recomendadas
                3. Começar com uma ou duas ferramentas de auto-gerenciamento
                4. Acompanhar seu progresso

                Gostaria de saber mais sobre alguma estratégia específica?
                """
        else:
            message += """
                ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

                📊 **Next Steps:**
                1. Review the complete profile (available for download)
                2. Explore the recommended treatment strategies
                3. Start with one or two self-management tools
                4. Track your progress

                Would you like to know more about any specific strategy?
                """

        return message.strip()

    def _handle_followup(self, user_message: str, language: str) -> Dict[str, Any]:
        if language == "pt":
            message = """
                Para obter informações detalhadas sobre as estratégias de tratamento, recomendo:

                1. **Baixar seu perfil completo** com todas as recomendações
                2. **Consultar um profissional de saúde** para discutir o plano
                3. **Começar gradualmente** com uma estratégia por vez

                Posso ajudá-lo com mais alguma coisa sobre seu perfil de dor?
                """
        else:
            message = """
                For detailed information about treatment strategies, I recommend:

                1. **Download your complete profile** with all recommendations
                2. **Consult a healthcare professional** to discuss the plan
                3. **Start gradually** with one strategy at a time

                Can I help you with anything else about your pain profile?
                """

        return {
            "message": message.strip(),
            "state": self.conversation_state,
            "requires_input": True,
        }


_complete_assessment_instance = None


def get_complete_assessment() -> CompletePainAssessment:
    global _complete_assessment_instance
    if _complete_assessment_instance is None:
        _complete_assessment_instance = CompletePainAssessment()
    return _complete_assessment_instance
