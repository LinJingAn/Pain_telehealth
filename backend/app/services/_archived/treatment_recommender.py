from typing import Dict, List, Any, Optional

TREATMENT_CARDS = {
    "T01": {
        "id": "T01",
        "name_pt": "Educação em Dor e Neurociência",
        "name_en": "Pain Education and Neuroscience",
        "description_pt": "Compreender como a dor funciona no cérebro e no corpo",
        "description_en": "Understanding how pain works in the brain and body",
        "focus": ["nociplastic", "all"],
        "always_for": ["D-02"],
    },
    "T02": {
        "id": "T02",
        "name_pt": "Educação/Neurociência da Dor",
        "name_en": "Pain Education/Neuroscience",
        "description_pt": "Entender os mecanismos da dor crônica e desmistificar crenças",
        "description_en": "Understand chronic pain mechanisms and debunk beliefs",
        "focus": ["nociplastic", "all"],
        "always_for": ["D-02"],
    },
    "T03": {
        "id": "T03",
        "name_pt": "Exposição Graduada (Graded Exposure)",
        "name_en": "Graded Exposure",
        "description_pt": "Retomar atividades temidas de forma gradual e segura",
        "description_en": "Gradually and safely resume feared activities",
        "focus": ["nociplastic", "fear"],
        "always_for": ["D-03"],
    },
    "T04": {
        "id": "T04",
        "name_pt": "Reestruturação Cognitiva",
        "name_en": "Cognitive Restructuring",
        "description_pt": "Identificar e modificar pensamentos catastróficos sobre a dor",
        "description_en": "Identify and modify catastrophic thoughts about pain",
        "focus": ["nociplastic", "catastrophizing"],
        "always_for": ["D-04"],
    },
    "T05": {
        "id": "T05",
        "name_pt": "Pacing e Agendamento de Atividades",
        "name_en": "Pacing and Activity Scheduling",
        "description_pt": "Distribuir atividades de forma equilibrada ao longo do dia/semana",
        "description_en": "Distribute activities evenly throughout the day/week",
        "focus": ["all"],
        "always_for": ["D-05"],
    },
    "T06": {
        "id": "T06",
        "name_pt": "Exercício Terapêutico e Condicionamento",
        "name_en": "Therapeutic Exercise and Conditioning",
        "description_pt": "Programa estruturado de fortalecimento e função",
        "description_en": "Structured strengthening and function program",
        "focus": ["nociceptive", "movement"],
        "always_for": ["D-06"],
    },
    "T07": {
        "id": "T07",
        "name_pt": "Técnicas Mente-Corpo (Respiração, Mindfulness)",
        "name_en": "Mind-Body Techniques (Breathing, Mindfulness)",
        "description_pt": "Práticas de regulação do sistema nervoso e redução de estresse",
        "description_en": "Nervous system regulation and stress reduction practices",
        "focus": ["nociplastic", "stress"],
        "always_for": ["D-07"],
    },
    "T08": {
        "id": "T08",
        "name_pt": "Plano de Crise (Protocolo de Resgate)",
        "name_en": "Crisis Plan (Rescue Protocol)",
        "description_pt": "Estratégias definidas para lidar com picos de dor",
        "description_en": "Defined strategies to handle pain spikes",
        "focus": ["all"],
        "always_for": ["D-08"],
    },
    "T09": {
        "id": "T09",
        "name_pt": "Adesão Digital e Monitoramento",
        "name_en": "Digital Adherence and Monitoring",
        "description_pt": "Ferramentas digitais para acompanhar progresso e sintomas",
        "description_en": "Digital tools to track progress and symptoms",
        "focus": ["all"],
        "conditional": True,
    },
    "T10": {
        "id": "T10",
        "name_pt": "Farmacologia (Revisão de Medicação)",
        "name_en": "Pharmacology (Medication Review)",
        "description_pt": "Revisão e otimização do uso de medicamentos não-opioides",
        "description_en": "Review and optimization of non-opioid medication use",
        "focus": ["nociceptive", "neuropathic"],
        "conditional": True,
    },
    "T11": {
        "id": "T11",
        "name_pt": "Revisão de Medicação Não-Opioide",
        "name_en": "Non-Opioid Medication Review",
        "description_pt": "Avaliar e otimizar medicações atuais",
        "description_en": "Evaluate and optimize current medications",
        "focus": ["nociceptive", "neuropathic"],
        "always_for": ["D-02"],
        "conditional": True,
    },
}


class TreatmentRecommender:
    def __init__(self):
        self.treatment_cards = TREATMENT_CARDS

    def get_recommendations(
        self,
        dt_assessment: Dict[str, Any],
        iasp_assessment: Dict[str, Any],
        language: str = "pt",
    ) -> Dict[str, List[Dict]]:
        always_treatments = []
        conditional_treatments = []

        primary_category = dt_assessment.get("primary_category", "")
        primary_mechanism = iasp_assessment.get("primary_mechanism", "")
        is_mixed = iasp_assessment.get("is_mixed", False)
        scores = iasp_assessment.get("scores", {})

        dt_treatments = dt_assessment.get("treatment_cards", {})

        for card_id in dt_treatments.get("always", []):
            if card_id in self.treatment_cards:
                card = self._format_card(card_id, language)
                card["reason"] = (
                    f"Requerido para {dt_assessment.get('category_name', '')}"
                )
                always_treatments.append(card)

        for cond in dt_treatments.get("conditional", []):
            card_id = cond.get("then") if isinstance(cond, dict) else cond
            condition = (
                cond.get("if", "condição específica") if isinstance(cond, dict) else ""
            )

            if card_id in self.treatment_cards:
                card = self._format_card(card_id, language)
                card["reason"] = f"Recomendado devido a: {condition}"
                conditional_treatments.append(card)

        mechanism_treatments = self._get_mechanism_treatments(
            primary_mechanism, is_mixed, scores, language
        )

        for treatment in mechanism_treatments["always"]:
            if not any(t["id"] == treatment["id"] for t in always_treatments):
                always_treatments.append(treatment)

        for treatment in mechanism_treatments["conditional"]:
            if not any(t["id"] == treatment["id"] for t in conditional_treatments):
                conditional_treatments.append(treatment)

        always_treatments = self._prioritize_treatments(always_treatments)

        return {"always": always_treatments, "conditional": conditional_treatments}

    def _get_mechanism_treatments(
        self, mechanism: str, is_mixed: bool, scores: Dict[str, float], language: str
    ) -> Dict[str, List[Dict]]:
        always = []
        conditional = []

        if mechanism == "nociceptive" or (
            is_mixed and scores.get("nociceptive", 0) >= 3
        ):
            card = self._format_card("T06", language)
            card["reason"] = "Dor nociceptiva se beneficia de exercício terapêutico"
            always.append(card)

            card = self._format_card("T11", language)
            card["reason"] = "Considerar medicação não-opioide para dor nociceptiva"
            conditional.append(card)

        if mechanism == "neuropathic" or (
            is_mixed and scores.get("neuropathic", 0) >= 3
        ):
            card = self._format_card("T11", language)
            card["reason"] = "Dor neuropática pode requerer medicação específica"
            conditional.append(card)

            card = self._format_card("T04", language)
            card["reason"] = (
                "Componente neuropático pode gerar pensamentos catastróficos"
            )
            conditional.append(card)

        if mechanism == "nociplastic" or (
            is_mixed and scores.get("nociplastic", 0) >= 3
        ):
            card = self._format_card("T01", language)
            card["reason"] = "Educação essencial para dor nociplástica"
            always.append(card)

            card = self._format_card("T07", language)
            card["reason"] = "Técnicas mente-corpo importantes para modulação central"
            always.append(card)

            card = self._format_card("T03", language)
            card["reason"] = "Exposição graduada ajuda a reduzir sensibilização"
            conditional.append(card)

        if is_mixed:
            card = self._format_card("T05", language)
            card["reason"] = "Pacing é crucial para dor mista"
            conditional.append(card)

        return {"always": always, "conditional": conditional}

    def _format_card(self, card_id: str, language: str) -> Dict[str, str]:
        card = self.treatment_cards.get(card_id, {})

        name_key = f"name_{language}"
        desc_key = f"description_{language}"

        return {
            "id": card_id,
            "name": card.get(name_key, card.get("name_pt", "")),
            "description": card.get(desc_key, card.get("description_pt", "")),
            "reason": "",
        }

    def _prioritize_treatments(self, treatments: List[Dict]) -> List[Dict]:
        priority_order = [
            "T01",
            "T02",
            "T03",
            "T04",
            "T05",
            "T06",
            "T07",
            "T08",
            "T09",
            "T10",
            "T11",
        ]

        def get_priority(treatment):
            card_id = treatment["id"]
            try:
                return priority_order.index(card_id)
            except ValueError:
                return 999

        return sorted(treatments, key=get_priority)

    def get_treatment_card_details(
        self, card_id: str, language: str = "pt"
    ) -> Optional[Dict]:
        if card_id not in self.treatment_cards:
            return None

        card = self.treatment_cards[card_id]
        name_key = f"name_{language}"
        desc_key = f"description_{language}"

        return {
            "id": card_id,
            "name": card.get(name_key, card.get("name_pt", "")),
            "description": card.get(desc_key, card.get("description_pt", "")),
            "focus": card.get("focus", []),
            "always_for": card.get("always_for", []),
            "is_conditional": card.get("conditional", False),
        }


def get_treatment_recommendations(
    dt_assessment: Dict[str, Any], iasp_assessment: Dict[str, Any], language: str = "pt"
) -> Dict[str, List[Dict]]:
    recommender = TreatmentRecommender()
    return recommender.get_recommendations(dt_assessment, iasp_assessment, language)


_treatment_recommender_instance = None


def get_treatment_recommender() -> TreatmentRecommender:
    global _treatment_recommender_instance
    if _treatment_recommender_instance is None:
        _treatment_recommender_instance = TreatmentRecommender()
    return _treatment_recommender_instance
