"""
Pain Telehealth - Pain Profile Document Generator
Generates the 5-section Pain Profile document combining D-01 to D-08 and IASP assessments
"""
from typing import Dict, List, Any, Optional
from datetime import datetime
import json


class PainProfileGenerator:
    """
    Generates comprehensive pain profile documents.
    
    The profile combines:
    - Decision Tree assessment (D-01 to D-08)
    - IASP mechanism assessment (Noci/Neuro/Nocip)
    - Treatment recommendations
    - Red flags and cautions
    """
    
    def __init__(self):
        """Initialize the profile generator"""
        self.profile_data = None
        
    def generate_profile(
        self,
        dt_assessment: Dict[str, Any],
        iasp_assessment: Dict[str, Any],
        user_answers: Dict[str, Any],
        language: str = "pt"
    ) -> Dict[str, Any]:
        """
        Generate complete pain profile document.
        
        Args:
            dt_assessment: Decision Tree assessment results
            iasp_assessment: IASP scoring engine results
            user_answers: Dictionary of all user answers
            language: Output language ('pt' or 'en')
            
        Returns:
            Complete pain profile document
        """
        
        profile = {
            'generated_at': datetime.now().isoformat(),
            'language': language,
            'sections': {}
        }
        
        # Section 1: Primary Pain Pattern
        profile['sections']['section_1_pain_pattern'] = self._generate_section_1(
            dt_assessment, language
        )
        
        # Section 2: Suggested Mechanism (IASP Type)
        profile['sections']['section_2_mechanism'] = self._generate_section_2(
            iasp_assessment, language
        )
        
        # Section 3: Key Characteristics
        profile['sections']['section_3_characteristics'] = self._generate_section_3(
            dt_assessment, iasp_assessment, user_answers, language
        )
        
        # Section 4: Initial Self-Management Tools
        profile['sections']['section_4_treatment'] = self._generate_section_4(
            dt_assessment, iasp_assessment, language
        )
        
        # Section 5: Important Caution
        profile['sections']['section_5_caution'] = self._generate_section_5(
            dt_assessment, iasp_assessment, language
        )
        
        # Store for later access
        self.profile_data = profile
        
        return profile
    
    def _generate_section_1(self, dt_assessment: Dict, language: str) -> Dict[str, Any]:
        """
        Section 1: Primary Pain Pattern
        State the primary finding from D-01 to D-08
        """
        primary_category = dt_assessment.get('primary_category', 'Unknown')
        category_name = dt_assessment.get('category_name', '')
        description = dt_assessment.get('description', '')
        score = dt_assessment.get('score', 0)
        
        if language == "pt":
            title = "1. Padrão Principal de Dor"
            content = f"""
Seu perfil é altamente compatível com **{category_name}** (Categoria {primary_category}).

{description}

**Pontuação da categoria**: {score:.1f} pontos
"""
            # Check for mixed presentation
            if dt_assessment.get('is_mixed', False):
                other_categories = dt_assessment.get('contributing_categories', [])
                if other_categories:
                    content += f"\n**Nota**: Seu perfil também mostra características de: {', '.join(other_categories)}"
        
        else:  # English
            title = "1. Primary Pain Pattern"
            content = f"""
Your profile is highly compatible with **{category_name}** (Category {primary_category}).

{description}

**Category score**: {score:.1f} points
"""
            if dt_assessment.get('is_mixed', False):
                other_categories = dt_assessment.get('contributing_categories', [])
                if other_categories:
                    content += f"\n**Note**: Your profile also shows characteristics of: {', '.join(other_categories)}"
        
        return {
            'title': title,
            'content': content.strip(),
            'category_id': primary_category,
            'category_name': category_name,
            'score': score
        }
    
    def _generate_section_2(self, iasp_assessment: Dict, language: str) -> Dict[str, Any]:
        """
        Section 2: Suggested Mechanism (IASP Type)
        Translate findings to IASP pain type
        """
        mechanism = iasp_assessment.get('primary_mechanism', 'unknown')
        mechanism_name = iasp_assessment.get('mechanism_name', '')
        is_mixed = iasp_assessment.get('is_mixed', False)
        confidence = iasp_assessment.get('confidence', 'low')
        description = iasp_assessment.get('description', '')
        scores = iasp_assessment.get('scores', {})
        
        if language == "pt":
            title = "2. Mecanismo Sugerido (Tipo IASP)"
            
            if is_mixed:
                contributing = iasp_assessment.get('contributing_mechanisms', [])
                mech_names = []
                if 'nociceptive' in contributing:
                    mech_names.append("Nociceptiva")
                if 'neuropathic' in contributing:
                    mech_names.append("Neuropática")
                if 'nociplastic' in contributing:
                    mech_names.append("Nociplástica")
                
                content = f"""
O padrão sugere um mecanismo **Misto**, envolvendo: **{' + '.join(mech_names)}**.

Isso significa que sua dor tem características de múltiplos mecanismos:
"""
                if scores.get('nociceptive', 0) >= 3:
                    content += "\n- **Nociceptiva**: Relacionada a dano tecidual ou inflamação"
                if scores.get('neuropathic', 0) >= 3:
                    content += "\n- **Neuropática**: Relacionada a lesão ou doença do sistema nervoso"
                if scores.get('nociplastic', 0) >= 3:
                    content += "\n- **Nociplástica**: Relacionada a sensibilização do sistema nervoso central"
                
            else:
                content = f"""
O padrão sugere um mecanismo predominantemente **{mechanism_name}**.

{description}
"""
            
            confidence_text = {
                'high': 'Alta',
                'moderate': 'Moderada',
                'low': 'Baixa'
            }.get(confidence, 'Não determinada')
            
            content += f"\n\n**Confiança da avaliação**: {confidence_text}"
            content += f"\n\n**Pontuações detalhadas**:"
            content += f"\n- Nociceptiva: {scores.get('nociceptive', 0):.1f}"
            content += f"\n- Neuropática: {scores.get('neuropathic', 0):.1f}"
            content += f"\n- Nociplástica: {scores.get('nociplastic', 0):.1f}"
        
        else:  # English
            title = "2. Suggested Mechanism (IASP Type)"
            
            if is_mixed:
                contributing = iasp_assessment.get('contributing_mechanisms', [])
                mech_names = []
                if 'nociceptive' in contributing:
                    mech_names.append("Nociceptive")
                if 'neuropathic' in contributing:
                    mech_names.append("Neuropathic")
                if 'nociplastic' in contributing:
                    mech_names.append("Nociplastic")
                
                content = f"""
The pattern suggests a **Mixed** mechanism, involving: **{' + '.join(mech_names)}**.

This means your pain has characteristics of multiple mechanisms:
"""
                if scores.get('nociceptive', 0) >= 3:
                    content += "\n- **Nociceptive**: Related to tissue damage or inflammation"
                if scores.get('neuropathic', 0) >= 3:
                    content += "\n- **Neuropathic**: Related to nerve injury or disease"
                if scores.get('nociplastic', 0) >= 3:
                    content += "\n- **Nociplastic**: Related to central nervous system sensitization"
                
            else:
                content = f"""
The pattern suggests a predominantly **{mechanism_name}** mechanism.

{description}
"""
            
            confidence_text = {
                'high': 'High',
                'moderate': 'Moderate',
                'low': 'Low'
            }.get(confidence, 'Undetermined')
            
            content += f"\n\n**Assessment confidence**: {confidence_text}"
            content += f"\n\n**Detailed scores**:"
            content += f"\n- Nociceptive: {scores.get('nociceptive', 0):.1f}"
            content += f"\n- Neuropathic: {scores.get('neuropathic', 0):.1f}"
            content += f"\n- Nociplastic: {scores.get('nociplastic', 0):.1f}"
        
        return {
            'title': title,
            'content': content.strip(),
            'mechanism': mechanism,
            'mechanism_name': mechanism_name,
            'is_mixed': is_mixed,
            'confidence': confidence,
            'scores': scores
        }
    
    def _generate_section_3(
        self,
        dt_assessment: Dict,
        iasp_assessment: Dict,
        user_answers: Dict,
        language: str
    ) -> Dict[str, Any]:
        """
        Section 3: Key Characteristics
        List user's specific answers and findings
        """
        if language == "pt":
            title = "3. Características Principais"
            content = "Com base nas suas respostas, identificamos:\n"
            
            # Add key answers from Decision Tree
            if 'key_answers' in dt_assessment:
                content += "\n**Padrão Comportamental:**\n"
                for key, value in dt_assessment['key_answers'].items():
                    if value:
                        content += f"- {value}\n"
            
            # Add pattern info
            if 'pattern' in user_answers:
                content += f"\n**Padrão de dor**: {user_answers['pattern']}\n"
            
            if 'frequency' in user_answers:
                content += f"**Frequência**: {user_answers['frequency']}\n"
            
            if 'impact' in user_answers:
                content += f"**Impacto**: {user_answers['impact']}\n"
            
            # Add red flags if any
            red_flags = dt_assessment.get('red_flags', [])
            critical_flags = iasp_assessment.get('critical_flags', {})
            
            if red_flags or critical_flags:
                content += "\n**⚠️ Sinais de Alerta Identificados:**\n"
                for flag in red_flags:
                    content += f"- {flag}\n"
                for flag_type, flag_value in critical_flags.items():
                    if flag_value:
                        content += f"- {flag_type.capitalize()}\n"
        
        else:  # English
            title = "3. Key Characteristics"
            content = "Based on your answers, we identified:\n"
            
            if 'key_answers' in dt_assessment:
                content += "\n**Behavioral Pattern:**\n"
                for key, value in dt_assessment['key_answers'].items():
                    if value:
                        content += f"- {value}\n"
            
            if 'pattern' in user_answers:
                content += f"\n**Pain pattern**: {user_answers['pattern']}\n"
            
            if 'frequency' in user_answers:
                content += f"**Frequency**: {user_answers['frequency']}\n"
            
            if 'impact' in user_answers:
                content += f"**Impact**: {user_answers['impact']}\n"
            
            red_flags = dt_assessment.get('red_flags', [])
            critical_flags = iasp_assessment.get('critical_flags', {})
            
            if red_flags or critical_flags:
                content += "\n**⚠️ Alert Signs Identified:**\n"
                for flag in red_flags:
                    content += f"- {flag}\n"
                for flag_type, flag_value in critical_flags.items():
                    if flag_value:
                        content += f"- {flag_type.capitalize()}\n"
        
        return {
            'title': title,
            'content': content.strip(),
            'red_flags': red_flags if 'red_flags' in locals() else [],
            'critical_flags': critical_flags if 'critical_flags' in locals() else {}
        }
    
    def _generate_section_4(
        self,
        dt_assessment: Dict,
        iasp_assessment: Dict,
        language: str
    ) -> Dict[str, Any]:
        """
        Section 4: Initial Self-Management Tools
        Provide specific, actionable recommendations (T-xx treatment cards)
        """
        from app.services.treatment_recommender import get_treatment_recommendations
        
        # Get treatment recommendations
        treatment_recs = get_treatment_recommendations(dt_assessment, iasp_assessment, language)
        
        if language == "pt":
            title = "4. Ferramentas Iniciais de Auto-Gerenciamento"
            content = "Com base neste perfil, seu plano deve **sempre incluir**:\n\n"
            
            for rec in treatment_recs['always']:
                content += f"**{rec['id']}**: {rec['name']}\n"
                content += f"- {rec['description']}\n\n"
            
            if treatment_recs['conditional']:
                content += "\n**Estratégias específicas recomendadas**:\n\n"
                for rec in treatment_recs['conditional']:
                    content += f"**{rec['id']}**: {rec['name']}\n"
                    content += f"- {rec['description']}\n"
                    content += f"- *Razão*: {rec['reason']}\n\n"
        
        else:  # English
            title = "4. Initial Self-Management Tools"
            content = "Based on this profile, your plan should **always include**:\n\n"
            
            for rec in treatment_recs['always']:
                content += f"**{rec['id']}**: {rec['name']}\n"
                content += f"- {rec['description']}\n\n"
            
            if treatment_recs['conditional']:
                content += "\n**Specific recommended strategies**:\n\n"
                for rec in treatment_recs['conditional']:
                    content += f"**{rec['id']}**: {rec['name']}\n"
                    content += f"- {rec['description']}\n"
                    content += f"- *Reason*: {rec['reason']}\n\n"
        
        return {
            'title': title,
            'content': content.strip(),
            'always_treatments': treatment_recs['always'],
            'conditional_treatments': treatment_recs['conditional']
        }
    
    def _generate_section_5(
        self,
        dt_assessment: Dict,
        iasp_assessment: Dict,
        language: str
    ) -> Dict[str, Any]:
        """
        Section 5: Important Caution
        Display required disclaimer
        """
        has_critical_flags = bool(iasp_assessment.get('critical_flags', {}))
        has_red_flags = bool(dt_assessment.get('red_flags', []))
        
        if language == "pt":
            title = "5. Atenção Importante"
            
            if has_critical_flags or has_red_flags:
                content = """
⚠️ **ATENÇÃO MÉDICA NECESSÁRIA**

Identificamos sinais que requerem avaliação médica profissional. Por favor, consulte um profissional de saúde o mais breve possível para:
- Avaliação clínica completa
- Exames complementares se necessário
- Orientação terapêutica especializada

**Este perfil é informativo e NÃO substitui uma consulta médica.**
"""
            else:
                content = """
📋 **Aviso Importante**

Este é um perfil informativo baseado nas suas respostas e **não constitui um diagnóstico médico**.

Por favor, consulte um profissional de saúde qualificado para:
- Avaliação clínica completa
- Diagnóstico definitivo
- Plano de tratamento personalizado

As estratégias de auto-gerenciamento sugeridas são complementares e devem ser discutidas com seu médico ou fisioterapeuta.
"""
        
        else:  # English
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
            'title': title,
            'content': content.strip(),
            'requires_urgent_care': has_critical_flags or has_red_flags
        }
    
    def format_as_text(self, profile: Optional[Dict] = None) -> str:
        """
        Format the profile as plain text for display or export.
        
        Args:
            profile: Profile dictionary (uses stored profile if not provided)
            
        Returns:
            Formatted text string
        """
        if profile is None:
            profile = self.profile_data
        
        if not profile:
            return "No profile data available"
        
        sections = profile.get('sections', {})
        
        output = "=" * 70 + "\n"
        output += "PERFIL DE DOR / PAIN PROFILE\n"
        output += "=" * 70 + "\n\n"
        output += f"Gerado em / Generated at: {profile.get('generated_at', 'Unknown')}\n"
        output += "\n" + "=" * 70 + "\n\n"
        
        # Add each section
        for section_key in ['section_1_pain_pattern', 'section_2_mechanism', 
                            'section_3_characteristics', 'section_4_treatment', 
                            'section_5_caution']:
            section = sections.get(section_key, {})
            if section:
                output += f"{section.get('title', '')}\n"
                output += "-" * 70 + "\n"
                output += f"{section.get('content', '')}\n"
                output += "\n" + "=" * 70 + "\n\n"
        
        return output
    
    def format_as_html(self, profile: Optional[Dict] = None) -> str:
        """
        Format the profile as HTML for web display.
        
        Args:
            profile: Profile dictionary (uses stored profile if not provided)
            
        Returns:
            HTML string
        """
        if profile is None:
            profile = self.profile_data
        
        if not profile:
            return "<p>No profile data available</p>"
        
        sections = profile.get('sections', {})
        
        html = '<div class="pain-profile">\n'
        html += '<h1>Perfil de Dor</h1>\n'
        html += f'<p class="timestamp">Gerado em: {profile.get("generated_at", "Unknown")}</p>\n'
        
        for section_key in ['section_1_pain_pattern', 'section_2_mechanism', 
                            'section_3_characteristics', 'section_4_treatment', 
                            'section_5_caution']:
            section = sections.get(section_key, {})
            if section:
                html += f'<div class="section {section_key}">\n'
                html += f'<h2>{section.get("title", "")}</h2>\n'
                
                # Convert markdown-style content to HTML
                content = section.get('content', '')
                content = content.replace('**', '<strong>').replace('**', '</strong>')
                content = content.replace('\n\n', '</p><p>')
                content = content.replace('\n', '<br>')
                
                html += f'<div class="content"><p>{content}</p></div>\n'
                html += '</div>\n'
        
        html += '</div>\n'
        
        return html
    
    def export_as_json(self, profile: Optional[Dict] = None, filepath: Optional[str] = None) -> str:
        """
        Export profile as JSON.
        
        Args:
            profile: Profile dictionary (uses stored profile if not provided)
            filepath: Optional file path to save to
            
        Returns:
            JSON string
        """
        if profile is None:
            profile = self.profile_data
        
        json_str = json.dumps(profile, indent=2, ensure_ascii=False)
        
        if filepath:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(json_str)
        
        return json_str


# Singleton instance
_profile_generator_instance = None

def get_profile_generator() -> PainProfileGenerator:
    """Get or create singleton profile generator instance"""
    global _profile_generator_instance
    if _profile_generator_instance is None:
        _profile_generator_instance = PainProfileGenerator()
    return _profile_generator_instance

