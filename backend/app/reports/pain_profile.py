def render_profile(data: dict) -> str:
    """Render pain profile as HTML"""
    patient_name = data.get('patient_name', 'Patient')
    mvi_score = data.get('mvi_score', 0)
    red_flags = data.get('red_flags', {})
    
    html = f"""
    <html>
    <head>
        <title>Pain Profile - {patient_name}</title>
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
            <h1>Pain Profile</h1>
            <p><strong>Patient:</strong> {patient_name}</p>
        </div>
        
        <div class="section">
            <h3>MVI Score</h3>
            <p class="score">Score: {mvi_score}/10</p>
        </div>
        
        <div class="section {'warning' if red_flags.get('has_red_flags') else ''}">
            <h3>Alert Signs</h3>
            {'<p><strong>⚠️ Alert signs detected!</strong></p>' if red_flags.get('has_red_flags') else '<p>No alert signs identified.</p>'}
            {f"<ul>{''.join([f'<li>{flag}</li>' for flag in red_flags.get('matches', [])])}</ul>" if red_flags.get('matches') else ''}
        </div>
        
        <div class="section">
            <h3>Recommendations</h3>
            <p>This profile was generated automatically. Always consult a healthcare professional for complete evaluation.</p>
        </div>
    </body>
    </html>
    """
    return html
