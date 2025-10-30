from typing import Dict, List, Any, Optional
from datetime import datetime
import json


class PainProfileGenerator:
    def __init__(self):
        self.profile_data = None

    def generate_profile(
        self,
        dt_assessment: Dict[str, Any],
        iasp_assessment: Dict[str, Any],
        user_answers: Dict[str, Any],
        language: str = "pt",
    ) -> Dict[str, Any]:
        profile = {
            "generated_at": datetime.now().isoformat(),
            "language": language,
            "sections": {},
        }

        profile["sections"]["section_1_pain_pattern"] = self._generate_section_1(
            dt_assessment, language
        )

        profile["sections"]["section_2_mechanism"] = self._generate_section_2(
            iasp_assessment, language
        )

        profile["sections"]["section_3_characteristics"] = self._generate_section_3(
            dt_assessment, iasp_assessment, user_answers, language
        )

        profile["sections"]["section_4_treatment"] = self._generate_section_4(
            dt_assessment, iasp_assessment, language
        )

        profile["sections"]["section_5_caution"] = self._generate_section_5(
            dt_assessment, iasp_assessment, language
        )

        self.profile_data = profile

        return profile

    def _generate_section_1(self, dt_assessment: Dict, language: str) -> Dict[str, Any]:
        primary_category = dt_assessment.get("primary_category", "Unknown")
        category_name = dt_assessment.get("category_name", "")
        description = dt_assessment.get("description", "")
        score = dt_assessment.get("score", 0)

        title = "1. Primary Pain Pattern"
        content = f"""
Your profile is highly compatible with **{category_name}** (Category {primary_category}).

{description}

**Category score**: {score:.1f} points
"""
        if dt_assessment.get("is_mixed", False):
            other_categories = dt_assessment.get("contributing_categories", [])
            if other_categories:
                content += f"\n**Note**: Your profile also shows characteristics of: {', '.join(other_categories)}"

        return {
            "title": title,
            "content": content.strip(),
            "category_id": primary_category,
            "category_name": category_name,
            "score": score,
        }

    def _generate_section_2(
        self, iasp_assessment: Dict, language: str
    ) -> Dict[str, Any]:
        mechanism = iasp_assessment.get("primary_mechanism", "unknown")
        mechanism_name = iasp_assessment.get("mechanism_name", "")
        is_mixed = iasp_assessment.get("is_mixed", False)
        confidence = iasp_assessment.get("confidence", "low")
        description = iasp_assessment.get("description", "")
        scores = iasp_assessment.get("scores", {})

        title = "2. Suggested Mechanism (IASP Type)"

        if is_mixed:
            contributing = iasp_assessment.get("contributing_mechanisms", [])
            mech_names = []
            if "nociceptive" in contributing:
                mech_names.append("Nociceptive")
            if "neuropathic" in contributing:
                mech_names.append("Neuropathic")
            if "nociplastic" in contributing:
                mech_names.append("Nociplastic")

            content = f"""
The pattern suggests a **Mixed** mechanism, involving: **{' + '.join(mech_names)}**.

This means your pain has characteristics of multiple mechanisms:
"""
            if scores.get("nociceptive", 0) >= 3:
                content += (
                    "\n- **Nociceptive**: Related to tissue damage or inflammation"
                )
            if scores.get("neuropathic", 0) >= 3:
                content += "\n- **Neuropathic**: Related to nerve injury or disease"
            if scores.get("nociplastic", 0) >= 3:
                content += "\n- **Nociplastic**: Related to central nervous system sensitization"

        else:
            content = f"""
The pattern suggests a predominantly **{mechanism_name}** mechanism.

{description}
"""

        confidence_text = {
            "high": "High",
            "moderate": "Moderate",
            "low": "Low",
        }.get(confidence, "Undetermined")

        content += f"\n\n**Assessment confidence**: {confidence_text}"
        content += f"\n\n**Detailed scores**:"
        content += f"\n- Nociceptive: {scores.get('nociceptive', 0):.1f}"
        content += f"\n- Neuropathic: {scores.get('neuropathic', 0):.1f}"
        content += f"\n- Nociplastic: {scores.get('nociplastic', 0):.1f}"

        return {
            "title": title,
            "content": content.strip(),
            "mechanism": mechanism,
            "mechanism_name": mechanism_name,
            "is_mixed": is_mixed,
            "confidence": confidence,
            "scores": scores,
        }

    def _generate_section_3(
        self,
        dt_assessment: Dict,
        iasp_assessment: Dict,
        user_answers: Dict,
        language: str,
    ) -> Dict[str, Any]:
        title = "3. Key Characteristics"
        content = "Based on your answers, we identified:\n"

        if "key_answers" in dt_assessment:
            content += "\n**Behavioral Pattern:**\n"
            for key, value in dt_assessment["key_answers"].items():
                if value:
                    content += f"- {value}\n"

        if "pattern" in user_answers:
            content += f"\n**Pain pattern**: {user_answers['pattern']}\n"

        if "frequency" in user_answers:
            content += f"**Frequency**: {user_answers['frequency']}\n"

        if "impact" in user_answers:
            content += f"**Impact**: {user_answers['impact']}\n"

        red_flags = dt_assessment.get("red_flags", [])
        critical_flags = iasp_assessment.get("critical_flags", {})

        if red_flags or critical_flags:
            content += "\n**⚠️ Alert Signs Identified:**\n"
            for flag in red_flags:
                content += f"- {flag}\n"
            for flag_type, flag_value in critical_flags.items():
                if flag_value:
                    content += f"- {flag_type.capitalize()}\n"

        return {
            "title": title,
            "content": content.strip(),
            "red_flags": red_flags if "red_flags" in locals() else [],
            "critical_flags": critical_flags if "critical_flags" in locals() else {},
        }

    def _generate_section_4(
        self, dt_assessment: Dict, iasp_assessment: Dict, language: str
    ) -> Dict[str, Any]:
        from app.services.treatment_recommender import get_treatment_recommendations

        treatment_recs = get_treatment_recommendations(
            dt_assessment, iasp_assessment, language
        )

        title = "4. Initial Self-Management Tools"
        content = "Based on this profile, your plan should **always include**:\n\n"

        for rec in treatment_recs["always"]:
            content += f"**{rec['id']}**: {rec['name']}\n"
            content += f"- {rec['description']}\n\n"

        if treatment_recs["conditional"]:
            content += "\n**Specific recommended strategies**:\n\n"
            for rec in treatment_recs["conditional"]:
                content += f"**{rec['id']}**: {rec['name']}\n"
                content += f"- {rec['description']}\n"
                content += f"- *Reason*: {rec['reason']}\n\n"

        return {
            "title": title,
            "content": content.strip(),
            "always_treatments": treatment_recs["always"],
            "conditional_treatments": treatment_recs["conditional"],
        }

    def _generate_section_5(
        self, dt_assessment: Dict, iasp_assessment: Dict, language: str
    ) -> Dict[str, Any]:
        has_critical_flags = bool(iasp_assessment.get("critical_flags", {}))
        has_red_flags = bool(dt_assessment.get("red_flags", []))

        title = "5. Important Caution"

        if has_critical_flags or has_red_flags:
            content = """
⚠️ **MEDICAL ATTENTION REQUIRED**

We have identified signs that require professional medical evaluation. Please consult a healthcare professional as soon as possible for:
- Complete clinical evaluation
- Complementary tests if necessary
- Specialized therapeutic guidance

**This profile is informational and does NOT replace a medical consultation.**
"""
        else:
            content = """
📋 **Important Notice**

This is an informational profile based on your answers and **does not constitute a medical diagnosis**.

Please consult a qualified healthcare professional for:
- Complete clinical evaluation
- Definitive diagnosis
- Personalized treatment plan

The suggested self-management strategies are complementary and should be discussed with your doctor or physiotherapist.
"""

        return {
            "title": title,
            "content": content.strip(),
            "requires_urgent_care": has_critical_flags or has_red_flags,
        }

    def format_as_text(self, profile: Optional[Dict] = None) -> str:
        if profile is None:
            profile = self.profile_data

        if not profile:
            return "No profile data available"

        sections = profile.get("sections", {})

        output = "=" * 70 + "\n"
        output += "PAIN PROFILE\n"
        output += "=" * 70 + "\n\n"
        output += (
            f"Generated at: {profile.get('generated_at', 'Unknown')}\n"
        )
        output += "\n" + "=" * 70 + "\n\n"

        for section_key in [
            "section_1_pain_pattern",
            "section_2_mechanism",
            "section_3_characteristics",
            "section_4_treatment",
            "section_5_caution",
        ]:
            section = sections.get(section_key, {})
            if section:
                output += f"{section.get('title', '')}\n"
                output += "-" * 70 + "\n"
                output += f"{section.get('content', '')}\n"
                output += "\n" + "=" * 70 + "\n\n"

        return output

    def format_as_html(self, profile: Optional[Dict] = None) -> str:
        if profile is None:
            profile = self.profile_data

        if not profile:
            return "<p>No profile data available</p>"

        sections = profile.get("sections", {})

        html = '<div class="pain-profile">\n'
        html += "<h1>Pain Profile</h1>\n"
        html += f'<p class="timestamp">Generated at: {profile.get("generated_at", "Unknown")}</p>\n'

        for section_key in [
            "section_1_pain_pattern",
            "section_2_mechanism",
            "section_3_characteristics",
            "section_4_treatment",
            "section_5_caution",
        ]:
            section = sections.get(section_key, {})
            if section:
                html += f'<div class="section {section_key}">\n'
                html += f'<h2>{section.get("title", "")}</h2>\n'

                content = section.get("content", "")
                content = content.replace("**", "<strong>").replace("**", "</strong>")
                content = content.replace("\n\n", "</p><p>")
                content = content.replace("\n", "<br>")

                html += f'<div class="content"><p>{content}</p></div>\n'
                html += "</div>\n"

        html += "</div>\n"

        return html

    def export_as_json(
        self, profile: Optional[Dict] = None, filepath: Optional[str] = None
    ) -> str:
        if profile is None:
            profile = self.profile_data

        json_str = json.dumps(profile, indent=2, ensure_ascii=False)

        if filepath:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(json_str)

        return json_str


_profile_generator_instance = None


def get_profile_generator() -> PainProfileGenerator:
    global _profile_generator_instance
    if _profile_generator_instance is None:
        _profile_generator_instance = PainProfileGenerator()
    return _profile_generator_instance
