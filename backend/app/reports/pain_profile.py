def render_profile(data: dict) -> str:
    """Render pain profile as HTML"""
    patient_name = data.get('patient_name', 'Paciente')
    mvi_score = data.get('mvi_score', 0)
    red_flags = data.get('red_flags', {})
    
    html = f"""
    <html>
    <head>
        <title>Perfil de Dor - {patient_name}</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            .header {{ background-color: #f0f8ff; padding: 15px; border-radius: 5px; }}
            .section {{ margin: 15px 0; padding: 10px; border-left: 3px solid #007bff; }}
            .warning {{ background-color: #fff3cd; border-color: #ffc107; }}
            .score {{ font-size: 1.2em; font-weight: bold; }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>Perfil de Dor</h1>
            <p><strong>Paciente:</strong> {patient_name}</p>
        </div>
        
        <div class="section">
            <h3>Pontuação MVI</h3>
            <p class="score">Pontuação: {mvi_score}/10</p>
        </div>
        
        <div class="section {'warning' if red_flags.get('has_red_flags') else ''}">
            <h3>Sinais de Alerta</h3>
            {'<p><strong>⚠️ Sinais de alerta detectados!</strong></p>' if red_flags.get('has_red_flags') else '<p>Nenhum sinal de alerta identificado.</p>'}
            {f"<ul>{''.join([f'<li>{flag}</li>' for flag in red_flags.get('matches', [])])}</ul>" if red_flags.get('matches') else ''}
        </div>
        
        <div class="section">
            <h3>Recomendações</h3>
            <p>Este perfil foi gerado automaticamente. Sempre consulte um profissional de saúde para avaliação completa.</p>
        </div>
    </body>
    </html>
    """
    return html
