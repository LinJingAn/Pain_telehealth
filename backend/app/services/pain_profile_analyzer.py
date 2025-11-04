"""
Pain Profile Analyzer
Generates comprehensive, therapeutic pain profiles based on collected data
"""

from typing import Dict, Any, List, Tuple
from datetime import datetime
import json
import asyncio
from openai import OpenAI
from app.core.config import settings


class PainProfileAnalyzer:
    """
    Analyzes collected pain data to generate comprehensive, therapeutic profiles
    Enhanced with vector database knowledge retrieval
    """
    
    def __init__(self, language: str = "pt"):
        self.language = language
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = "gpt-4o-mini"
        self.knowledge_base = None  # Will be initialized when needed
    
    def analyze_pain_pattern(self, collected_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze pain patterns to determine mechanisms and characteristics
        """
        
        # Extract key data points
        location = collected_data.get("sequence_1", {}).get("collected_data", {}).get("location", "unknown")
        duration = collected_data.get("sequence_1", {}).get("collected_data", {}).get("duration", "unknown")
        spread = collected_data.get("sequence_1", {}).get("collected_data", {}).get("spread_pattern", "unknown")
        quality = collected_data.get("sequence_1", {}).get("collected_data", {}).get("quality", [])
        
        allodynia = collected_data.get("sequence_2", {}).get("collected_data", {}).get("allodynia", False)
        hyperalgesia = collected_data.get("sequence_2", {}).get("collected_data", {}).get("hyperalgesia", False)
        sensory = collected_data.get("sequence_2", {}).get("collected_data", {}).get("sensory_symptoms", "")
        
        stress_impact = collected_data.get("sequence_3", {}).get("collected_data", {}).get("stress_impact", False)
        sleep_impact = collected_data.get("sequence_3", {}).get("collected_data", {}).get("sleep_impact", False)
        triggers = collected_data.get("sequence_3", {}).get("collected_data", {}).get("triggers", [])
        relief = collected_data.get("sequence_3", {}).get("collected_data", {}).get("relief_factors", [])
        
        # Determine pain mechanism
        mechanism = self._determine_pain_mechanism(
            spread, quality, allodynia, hyperalgesia, sensory, stress_impact, sleep_impact
        )
        
        # Calculate severity indicators
        severity_indicators = self._calculate_severity_indicators(
            duration, spread, allodynia, hyperalgesia, stress_impact, sleep_impact
        )
        
        # Generate treatment priorities
        treatment_priorities = self._generate_treatment_priorities(
            mechanism, severity_indicators, triggers, relief
        )
        
        return {
            "mechanism": mechanism,
            "severity_indicators": severity_indicators,
            "treatment_priorities": treatment_priorities,
            "raw_data": {
                "location": location,
                "duration": duration,
                "spread": spread,
                "quality": quality,
                "allodynia": allodynia,
                "hyperalgesia": hyperalgesia,
                "sensory": sensory,
                "stress_impact": stress_impact,
                "sleep_impact": sleep_impact,
                "triggers": triggers,
                "relief": relief
            }
        }
    
    def _determine_pain_mechanism(
        self, spread, quality, allodynia, hyperalgesia, sensory, stress_impact, sleep_impact
    ) -> Dict[str, Any]:
        """
        Determine the pain mechanism based on collected data
        """
        
        # Initialize scores for each mechanism
        nociceptive_score = 0
        neuropathic_score = 0
        nociplastic_score = 0
        
        # Neuropathic indicators
        if spread in ["down_leg", "down_arm", "radiating_leg", "radiating_arm"]:
            neuropathic_score += 3
        if isinstance(quality, list):
            neuropathic_keywords = ["burning", "tingling", "electric", "numbness", "sharp"]
            for q in quality:
                if any(keyword in str(q).lower() for keyword in neuropathic_keywords):
                    neuropathic_score += 2
        if sensory and any(word in str(sensory).lower() for word in ["burning", "tingling", "numbness"]):
            neuropathic_score += 2
            
        # Nociplastic indicators
        if allodynia:
            nociplastic_score += 3
        if hyperalgesia:
            nociplastic_score += 3
        if stress_impact:
            nociplastic_score += 2
        if sleep_impact:
            nociplastic_score += 2
            
        # Nociceptive indicators
        if isinstance(quality, list):
            nociceptive_keywords = ["aching", "throbbing", "pressure", "stiffness"]
            for q in quality:
                if any(keyword in str(q).lower() for keyword in nociceptive_keywords):
                    nociceptive_score += 2
        if spread in ["localized", "one_place", "stays_in_one_spot"]:
            nociceptive_score += 2
            
        # Determine primary mechanism
        max_score = max(nociceptive_score, neuropathic_score, nociplastic_score)
        
        if max_score == 0:
            primary = "undetermined"
        elif neuropathic_score == max_score and neuropathic_score > 0:
            primary = "neuropathic"
        elif nociplastic_score == max_score and nociplastic_score > 0:
            primary = "nociplastic"
        else:
            primary = "nociceptive"
            
        # Check for mixed presentation
        significant_mechanisms = []
        if nociceptive_score > 2:
            significant_mechanisms.append("nociceptive")
        if neuropathic_score > 2:
            significant_mechanisms.append("neuropathic")
        if nociplastic_score > 2:
            significant_mechanisms.append("nociplastic")
            
        if len(significant_mechanisms) > 1:
            primary = "mixed"
            
        return {
            "primary": primary,
            "scores": {
                "nociceptive": nociceptive_score,
                "neuropathic": neuropathic_score,
                "nociplastic": nociplastic_score
            },
            "components": significant_mechanisms
        }
    
    def _calculate_severity_indicators(
        self, duration, spread, allodynia, hyperalgesia, stress_impact, sleep_impact
    ) -> Dict[str, Any]:
        """
        Calculate severity indicators based on multiple factors
        """
        
        chronicity_level = "acute"
        if "month" in str(duration):
            try:
                months = int(str(duration).split("_")[0])
                if months >= 3:
                    chronicity_level = "chronic"
                elif months >= 1:
                    chronicity_level = "subacute"
            except:
                pass
        elif "year" in str(duration):
            chronicity_level = "chronic"
        elif "week" in str(duration):
            chronicity_level = "subacute"
            
        # Calculate sensitization level
        sensitization_score = 0
        if allodynia:
            sensitization_score += 2
        if hyperalgesia:
            sensitization_score += 2
        if spread in ["spreading", "moves_around", "wandering"]:
            sensitization_score += 1
            
        sensitization_level = "none"
        if sensitization_score >= 4:
            sensitization_level = "high"
        elif sensitization_score >= 2:
            sensitization_level = "moderate"
        elif sensitization_score > 0:
            sensitization_level = "mild"
            
        # Calculate functional impact
        functional_impact = "low"
        impact_score = 0
        if stress_impact:
            impact_score += 1
        if sleep_impact:
            impact_score += 1
        if spread not in ["localized", "one_place"]:
            impact_score += 1
            
        if impact_score >= 3:
            functional_impact = "high"
        elif impact_score >= 2:
            functional_impact = "moderate"
            
        return {
            "chronicity": chronicity_level,
            "sensitization": sensitization_level,
            "functional_impact": functional_impact,
            "red_flags": []  # Would be populated from safety checks
        }
    
    def _generate_treatment_priorities(
        self, mechanism, severity, triggers, relief
    ) -> List[str]:
        """
        Generate prioritized treatment recommendations
        """
        
        priorities = []
        
        # Based on mechanism
        if mechanism["primary"] == "neuropathic":
            priorities.append("nerve_pain_management")
            priorities.append("desensitization_techniques")
        elif mechanism["primary"] == "nociplastic":
            priorities.append("central_sensitization_education")
            priorities.append("stress_management")
            priorities.append("sleep_optimization")
        elif mechanism["primary"] == "nociceptive":
            priorities.append("tissue_healing_support")
            priorities.append("movement_therapy")
        elif mechanism["primary"] == "mixed":
            priorities.append("multimodal_approach")
            priorities.append("comprehensive_assessment")
            
        # Based on severity indicators
        if severity["sensitization"] in ["high", "moderate"]:
            priorities.append("graded_exposure")
            priorities.append("pain_neuroscience_education")
            
        if severity["functional_impact"] in ["high", "moderate"]:
            priorities.append("pacing_strategies")
            priorities.append("activity_modification")
            
        if severity["chronicity"] == "chronic":
            priorities.append("self_management_skills")
            priorities.append("psychological_support")
            
        # Based on relief factors
        if relief and len(relief) > 0:
            priorities.append("enhance_existing_relief")
            
        # Remove duplicates and limit to top 5
        seen = set()
        unique_priorities = []
        for p in priorities:
            if p not in seen:
                seen.add(p)
                unique_priorities.append(p)
                
        return unique_priorities[:5]
    
    async def generate_comprehensive_profile_with_kb(
        self, 
        collected_data: Dict[str, Any],
        conversation_history: List[Dict[str, str]] = None,
        session_id: str = None
    ) -> str:
        """
        Generate a comprehensive pain profile enhanced with vector database knowledge
        """
        
        # Initialize knowledge base if needed
        if not self.knowledge_base:
            from app.services.vector_knowledge_base import get_knowledge_base
            self.knowledge_base = await get_knowledge_base()
        
        # Analyze the pain pattern
        analysis = self.analyze_pain_pattern(collected_data)
        
        # Get evidence-based recommendations from knowledge base
        kb_recommendations = await self.knowledge_base.get_treatment_recommendations(
            mechanism=analysis["mechanism"]["primary"],
            severity_indicators=analysis["severity_indicators"],
            triggers=analysis["raw_data"].get("triggers", []),
            relief_factors=analysis["raw_data"].get("relief", [])
        )
        
        # Find similar cases
        similar_cases = await self.knowledge_base.find_similar_cases(
            pain_profile={
                "raw_data": analysis["raw_data"],
                "mechanism_analysis": analysis["mechanism"],
                "severity_indicators": analysis["severity_indicators"]
            },
            limit=3
        )
        
        # Search for specific educational content
        education_query = self._create_education_query(analysis)
        educational_content = await self.knowledge_base.search_knowledge(
            query=education_query,
            limit=5
        )
        
        # Build enhanced context for AI generation
        context = {
            "analysis": analysis,
            "conversation_summary": self._summarize_conversation(conversation_history) if conversation_history else "",
            "language": self.language,
            "evidence_based_recommendations": kb_recommendations,
            "similar_cases": similar_cases,
            "educational_content": educational_content
        }
        
        # Generate profile using AI with knowledge base context
        profile = self._generate_ai_profile_with_evidence(context)
        
        # Store profile in vector database if session_id provided
        if session_id:
            profile_data = {
                **analysis,
                "session_id": session_id,
                "comprehensive_report": profile
            }
            await self.knowledge_base.store_patient_profile(session_id, profile_data)
        
        return profile
    
    def generate_comprehensive_profile(
        self, 
        collected_data: Dict[str, Any],
        conversation_history: List[Dict[str, str]] = None
    ) -> str:
        """
        Synchronous wrapper for comprehensive profile generation
        """
        
        # Try to use async version with knowledge base
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # If loop is already running, use the sync version without KB
                return self._generate_sync_profile(collected_data, conversation_history)
            else:
                # Run async version
                return loop.run_until_complete(
                    self.generate_comprehensive_profile_with_kb(
                        collected_data, conversation_history
                    )
                )
        except:
            # Fallback to sync version without knowledge base
            return self._generate_sync_profile(collected_data, conversation_history)
    
    def _generate_sync_profile(
        self,
        collected_data: Dict[str, Any],
        conversation_history: List[Dict[str, str]] = None
    ) -> str:
        """
        Generate profile without knowledge base (fallback)
        """
        
        analysis = self.analyze_pain_pattern(collected_data)
        
        context = {
            "analysis": analysis,
            "conversation_summary": self._summarize_conversation(conversation_history) if conversation_history else "",
            "language": self.language
        }
        
        return self._generate_ai_profile(context)
    
    def _summarize_conversation(self, history: List[Dict[str, str]]) -> str:
        """
        Summarize key points from conversation history
        """
        
        if not history:
            return ""
            
        key_messages = []
        for msg in history[-10:]:  # Last 10 messages
            if msg.get("role") == "user":
                key_messages.append(msg.get("content", ""))
                
        return " | ".join(key_messages[-5:])  # Last 5 user messages
    
    def _create_education_query(self, analysis: Dict[str, Any]) -> str:
        """
        Create education search query based on pain analysis
        """
        
        parts = []
        
        mechanism = analysis.get("mechanism", {})
        if mechanism.get("primary"):
            parts.append(f"{mechanism['primary']} pain education")
        
        severity = analysis.get("severity_indicators", {})
        if severity.get("sensitization") in ["high", "moderate"]:
            parts.append("central sensitization management")
        
        if severity.get("chronicity") == "chronic":
            parts.append("chronic pain self-management")
        
        raw_data = analysis.get("raw_data", {})
        if raw_data.get("stress_impact"):
            parts.append("stress and pain relationship")
        
        if raw_data.get("sleep_impact"):
            parts.append("sleep and pain management")
        
        return " ".join(parts[:3])  # Limit to 3 topics
    
    def _generate_ai_profile_with_evidence(self, context: Dict[str, Any]) -> str:
        """
        Generate comprehensive profile using AI with evidence from knowledge base
        """
        
        language_name = "Portuguese" if self.language == "pt" else "English"
        
        # Format evidence-based content
        evidence_summary = self._format_evidence_for_prompt(context)
        similar_cases_summary = self._format_similar_cases(context.get("similar_cases", []))
        
        prompt = f"""Generate a comprehensive, therapeutic pain profile in {language_name}.

Context:
{json.dumps(context.get('analysis', {}), indent=2)}

**EVIDENCE-BASED RECOMMENDATIONS FROM KNOWLEDGE BASE:**
{evidence_summary}

**SIMILAR SUCCESSFUL CASES:**
{similar_cases_summary}

Create a DETAILED profile that includes:

1. **PAIN PATTERN SUMMARY**
   - Clear description incorporating evidence-based understanding
   - Reference similar cases if relevant

2. **MECHANISM ANALYSIS**
   - Explain based on clinical evidence from knowledge base
   - Use information from similar cases

3. **KEY FINDINGS**
   - Connect to evidence-based literature

4. **PERSONALIZED EVIDENCE-BASED RECOMMENDATIONS**
   - Use specific strategies from knowledge base
   - Include evidence level and why it applies to them
   - Reference successful treatments from similar cases

5. **SELF-CARE ACTION PLAN**
   - Based on proven strategies from knowledge base
   - Specific techniques that worked for similar cases

6. **EDUCATION & INSIGHTS**
   - Include key concepts from educational content retrieved
   - Evidence-based explanations

7. **NEXT STEPS**
   - Based on clinical guidelines from knowledge base
   - Include specific resources

IMPORTANT:
- Integrate the evidence naturally into the narrative
- Reference why specific recommendations are chosen based on evidence
- Make it personal while being evidence-based
- Mention when recommendations have strong vs moderate evidence"""

        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a compassionate pain specialist creating evidence-based pain profiles using clinical knowledge."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=2000
            )
            
            return completion.choices[0].message.content
            
        except Exception as e:
            print(f"Error generating AI profile with evidence: {str(e)}")
            return self._generate_ai_profile(context)
    
    def _format_evidence_for_prompt(self, context: Dict[str, Any]) -> str:
        """
        Format evidence-based recommendations for the prompt
        """
        
        kb_recs = context.get("evidence_based_recommendations", {})
        formatted_parts = []
        
        for category, items in kb_recs.items():
            if items:
                formatted_parts.append(f"\n{category.replace('_', ' ').title()}:")
                for item in items[:2]:  # Limit to top 2 per category
                    formatted_parts.append(f"- {item['title']}: {item['content'][:200]}...")
                    formatted_parts.append(f"  Evidence level: {item.get('evidence_level', 'moderate')}")
        
        educational = context.get("educational_content", [])
        if educational:
            formatted_parts.append("\nKey Educational Points:")
            for item in educational[:3]:
                formatted_parts.append(f"- {item.get('title', '')}: {item.get('content', '')[:150]}...")
        
        return "\n".join(formatted_parts) if formatted_parts else "No specific evidence retrieved"
    
    def _format_similar_cases(self, similar_cases: List[Dict[str, Any]]) -> str:
        """
        Format similar cases for the prompt
        """
        
        if not similar_cases:
            return "No highly similar cases found"
        
        formatted_parts = []
        for i, case in enumerate(similar_cases[:2], 1):
            formatted_parts.append(f"\nCase {i} (Similarity: {case.get('similarity', 0):.1%}):")
            formatted_parts.append(f"Description: {case.get('case_description', 'N/A')[:150]}...")
            
            treatments = case.get('successful_treatments', {})
            if treatments:
                formatted_parts.append("Successful treatments:")
                if isinstance(treatments, dict):
                    for treatment, details in list(treatments.items())[:3]:
                        formatted_parts.append(f"  - {treatment}: {details}")
                elif isinstance(treatments, list):
                    for treatment in treatments[:3]:
                        formatted_parts.append(f"  - {treatment}")
            
            outcome = case.get('outcome', '')
            if outcome:
                formatted_parts.append(f"Outcome: {outcome[:100]}...")
        
        return "\n".join(formatted_parts)
    
    def _generate_ai_profile(self, context: Dict[str, Any]) -> str:
        """
        Generate comprehensive profile using AI
        """
        
        language_name = "Portuguese" if self.language == "pt" else "English"
        
        prompt = f"""Generate a comprehensive, therapeutic pain profile in {language_name}.

Context:
{json.dumps(context, indent=2)}

Create a DETAILED profile that includes:

1. **PAIN PATTERN SUMMARY**
   - Clear description of pain location and spread
   - Duration and chronicity assessment
   - Quality and characteristics

2. **MECHANISM ANALYSIS**
   - Explain the likely pain mechanism (nociceptive/neuropathic/nociplastic)
   - What this means for the patient in simple terms
   - Why their symptoms suggest this mechanism

3. **KEY FINDINGS**
   - Sensitization indicators (if present)
   - Modulating factors impact
   - Functional limitations observed

4. **PERSONALIZED RECOMMENDATIONS**
   - Top 3-5 specific strategies based on their profile
   - Explain WHY each recommendation is relevant to THEIR situation
   - Include both immediate relief and long-term management

5. **SELF-CARE ACTION PLAN**
   - Concrete steps they can start today
   - How to implement the recommendations
   - What to monitor and track

6. **EDUCATION & INSIGHTS**
   - Key concept they should understand about their pain
   - How their nervous system is responding
   - Encouraging, hopeful messaging

7. **NEXT STEPS**
   - When to seek additional help
   - What questions to ask healthcare providers
   - Resources for continued learning

Format with clear sections, use bullet points, and make it feel personalized and helpful.
The tone should be warm, professional, and empowering.
Include specific references to what THEY mentioned (not generic).
Make them feel heard, understood, and equipped with a clear path forward."""

        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a compassionate pain specialist creating detailed, therapeutic pain profiles."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=1500
            )
            
            return completion.choices[0].message.content
            
        except Exception as e:
            print(f"Error generating AI profile: {str(e)}")
            return self._generate_fallback_profile(context)
    
    def _generate_fallback_profile(self, context: Dict[str, Any]) -> str:
        """
        Generate fallback profile if AI generation fails
        """
        
        analysis = context.get("analysis", {})
        mechanism = analysis.get("mechanism", {})
        severity = analysis.get("severity_indicators", {})
        raw_data = analysis.get("raw_data", {})
        
        if self.language == "pt":
            return f"""
✅ **SEU PERFIL DE DOR DETALHADO**

📍 **Padrão da Dor**
• Localização: {raw_data.get('location', 'não especificado')}
• Duração: {raw_data.get('duration', 'não especificado')}
• Propagação: {raw_data.get('spread', 'não especificado')}
• Qualidade: {', '.join(raw_data.get('quality', ['não especificado']))}

🔬 **Análise do Mecanismo**
• Tipo principal: {mechanism.get('primary', 'a determinar')}
• Nível de sensibilização: {severity.get('sensitization', 'não avaliado')}
• Cronicidade: {severity.get('chronicity', 'não determinado')}

💡 **Recomendações Principais**
Com base no seu perfil, recomendamos focar em estratégias de manejo multimodal.

📋 **Próximos Passos**
1. Compartilhe este perfil com seu profissional de saúde
2. Monitore seus sintomas diariamente
3. Implemente gradualmente as estratégias recomendadas
"""
        else:
            return f"""
✅ **YOUR DETAILED PAIN PROFILE**

📍 **Pain Pattern**
• Location: {raw_data.get('location', 'not specified')}
• Duration: {raw_data.get('duration', 'not specified')}
• Spread: {raw_data.get('spread', 'not specified')}
• Quality: {', '.join(raw_data.get('quality', ['not specified']))}

🔬 **Mechanism Analysis**
• Primary type: {mechanism.get('primary', 'to be determined')}
• Sensitization level: {severity.get('sensitization', 'not assessed')}
• Chronicity: {severity.get('chronicity', 'not determined')}

💡 **Main Recommendations**
Based on your profile, we recommend focusing on multimodal management strategies.

📋 **Next Steps**
1. Share this profile with your healthcare provider
2. Monitor your symptoms daily
3. Gradually implement recommended strategies
"""


__all__ = ["PainProfileAnalyzer"]
