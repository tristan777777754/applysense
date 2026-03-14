from app.parsing import extract_text_from_html, parse_job_text, parse_resume_text


def test_parse_resume_text_extracts_skills():
    resume = parse_resume_text("Data analyst with Python, SQL, Tableau and statistics experience. Master of Data Science.")
    assert "Python" in resume.skills
    assert "SQL" in resume.skills


def test_parse_job_text_extracts_title_and_skills():
    job = parse_job_text("Graduate Data Analyst. Company: Example Analytics. Need Python, SQL, Tableau, statistics and stakeholder communication.")
    assert job.title.startswith("Graduate Data Analyst")
    assert "Python" in job.required_skills or "Python" in job.preferred_skills


def test_extract_text_from_html_removes_tags_and_scripts():
    html = """
    <html>
      <head><script>console.log('ignore')</script></head>
      <body>
        <h1>Graduate Data Analyst</h1>
        <p>Company: Example Analytics</p>
        <div>Need Python, SQL, Tableau and statistics.</div>
      </body>
    </html>
    """
    text = extract_text_from_html(html)
    assert "Graduate Data Analyst" in text
    assert "Python" in text
    assert "console.log" not in text
