"""Presentation-only views. Never submit answers or modify interview progress."""
import ast
import json
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'demo'


def explanation_toggle():
    st.sidebar.toggle('Show how it works', key='explain_enabled', value=False,
                      help='Inspect the current inputs, processing, and code without changing the result.')
    st.sidebar.caption('Built through human-guided learning. Explore the implementation at your own pace.')


def source_card(relative_path, symbol):
    """Display a curated symbol directly from source, so snippets cannot become stale."""
    source = (ROOT / relative_path).read_text(encoding='utf-8')
    node = next((n for n in ast.walk(ast.parse(source))
                 if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == symbol), None)
    if node:
        with st.expander('View the relevant code · ' + symbol):
            st.caption(f'{relative_path} · line {node.lineno} · current checkout')
            st.code(ast.get_source_segment(source, node), language='python', line_numbers=True)


def sample_resume_download():
    path = ASSETS / 'fictional_resume.pdf'
    if path.exists():
        st.download_button('Download fictional sample resume', path.read_bytes(),
                           file_name=path.name, mime='application/pdf', on_click='ignore')
        st.caption('Alex Morgan · fictional candidate · try the Python Backend domain.')


def explain_ats(full_text, chunks, domain_data, result):
    if not st.session_state.get('explain_enabled'):
        return
    with st.container(border=True):
        st.subheader('Explain this step: resume to result')
        st.caption('INPUT → EXTRACT → MATCH → ADD WEIGHTS → ASSIGN TIER')
        st.write('PyPDF2 reads text from each page. The whitespace split produces words; '
                 'the scorer rejoins them, lowercases the text, and checks the configured substrings.')
        with st.expander('Inspect this upload’s extracted text'):
            st.text(full_text[:3000])
            st.caption(f'{len(chunks)} words. Preview limited to 3,000 characters; all extracted text is scored.')
        st.write('Matched terms in this run')
        st.dataframe(result['matched_skills'], hide_index=True, use_container_width=True)
        weights = [str(item['weight']) for item in result['matched_skills']]
        st.code((' + '.join(weights) or '0') + ' = ' + str(result['total_score']), language=None)
        st.write('Domain configuration and tier boundaries')
        st.json(domain_data, expanded=False)
        st.caption('Why JSON? The small keyword vocabulary and weights are readable and easy to change. '
                   'This is configured keyword coverage; there is no model request in this path. '
                   'The raw sum is not a percentage. Some configured expert bands exceed the available weights.')
        source_card('ATS/ScoreCalculator.py', 'ScoreCalculator')


def explain_generation():
    if not st.session_state.get('explain_enabled'):
        return
    with st.container(border=True):
        st.subheader('Explain this step: request 15 questions')
        st.write('Your domain and difficulty are inserted into a prompt. The provider returns text. '
                 'The parser accepts numbered lines, requires at least 15 questions, and keeps the first 15.')
        if st.session_state.get('stage') == 'interview':
            st.write(f"Domain: {st.session_state.domain} · Difficulty: {st.session_state.difficulty} · "
                     f"Questions in this session: {len(st.session_state.questions_list)}")
        if st.session_state.get('generation_trace'):
            st.dataframe(st.session_state.generation_trace, hide_index=True, use_container_width=True)
        source_card('YourInterviewer/Geminiapi.py', 'ask_llm')
        source_card('YourInterviewer/app.py', 'parse_questions')
        st.caption('Why HTTP and fallback? requests keeps the integration explicit. Providers are attempted '
                   'in order until one succeeds. Cloud prompts leave the app server; Ollama is a local option.')


@st.fragment(run_every=2)
def explain_evaluations():
    if not st.session_state.get('explain_enabled'):
        return
    futures = st.session_state.get('pending_evaluations', {})
    history = st.session_state.agent.history if st.session_state.get('agent') else []
    completed = sum(f.done() for f in futures.values())
    with st.container(border=True):
        st.subheader('Explain this step: background evaluation')
        cols = st.columns(3)
        cols[0].metric('Submitted', len(futures) + len(history))
        cols[1].metric('Pending', len(futures) - completed)
        cols[2].metric('Completed', completed + len(history))
        st.caption('Two workers evaluate answers. The UI advances immediately. Pending includes queued and '
                   'running requests. The final report collects results in question order, not finish order.')
        rows = []
        records = list(enumerate(history, 1))
        for index, future in sorted(futures.items()):
            if future.done():
                try:
                    records.append((index + 1, future.result()))
                except Exception:
                    rows.append({'question': index + 1, 'status': 'worker failed'})
        for index, record in records:
            for entry in record.get('trace', []):
                rows.append({'question': index, **entry})
        if rows:
            st.dataframe(rows, hide_index=True, use_container_width=True)
        if records:
            latest_index, latest_record = max(records, key=lambda item: item[0])
            with st.expander(f"Inspect completed evaluation for question {latest_index}"):
                st.write(latest_record.get('question', ''))
                st.caption(f"Extracted score: {latest_record.get('score', 0)} / 10")
                st.text(latest_record.get('evaluation', ''))
        if history:
            st.write(f"Total: {st.session_state.agent.total_score} / {len(history) * 10}. "
                     f"Average: {st.session_state.agent.total_score / len(history):.2f} / 10.")
        source_card('YourInterviewer/interview_agent.py', 'evaluate_answer_for_background')
        source_card('YourInterviewer/interview_agent.py', 'extract_score')
        st.caption('Why futures? Each answer gets its own result without changing shared history in a worker. '
                   'The report stage adds each evaluation once. A missing parsed score currently becomes zero.')


def render_recorded_example():
    path = ASSETS / 'recorded_interview.json'
    if not path.exists():
        st.info('The recorded example has not been captured yet. The live interview remains available.')
        return
    data = json.loads(path.read_text(encoding='utf-8'))
    st.info('Recorded example from a completed session — not a live result.')
    st.caption(f"Fictional candidate: {data['candidate']} · {data['domain']} · {data['difficulty']} · "
               f"Recorded {data['recorded_at']} · {len(data['evaluations'])} evaluated answers")
    st.write('These questions and evaluations came from an actual model run. '
             'The candidate answers were supplied for this demonstration. Viewing this record does not touch your active interview.')
    st.download_button('Download recorded example report', data['report'],
                       file_name='smarthire_recorded_example.txt', mime='text/plain', on_click='ignore')
    with st.expander('Read the complete recorded report'):
        st.text(data['report'])
    st.dataframe([{'question': i + 1, 'score': r['score'],
                   'provider': next((t['provider'] for t in r.get('trace', []) if t['status'] == 'completed'), 'unknown')}
                  for i, r in enumerate(data['evaluations'])], hide_index=True, use_container_width=True)


def render_walkthrough():
    st.caption('SMART HIRE / PROJECT WALKTHROUGH')
    st.title('Follow the data. Understand the decisions.')
    st.write('A five-to-seven-minute tour of a human-guided learning project: '
             'from a PDF and a prompt to a score and an interview report.')
    st.caption('Your active interview is preserved while you explore this page.')
    stops = ['Purpose', 'Resume pipeline', 'AI requests', 'Background work', 'Reports & deployment']
    step = st.radio('Choose a stop', stops, horizontal=True, key='tour_stop')
    if step == stops[0]:
        st.subheader('Two journeys, one Python application')
        st.write('I built SmartHire to understand interfaces, document processing, structured data, '
                 'HTTP integrations, background tasks, and report generation in one complete application.')
        st.graphviz_chart('''digraph { rankdir=LR; node [shape=box, style="rounded,filled", fillcolor="#fff7ed", fontname="Helvetica"];
            Browser -> Streamlit; Streamlit -> "PDF extraction"; "PDF extraction" -> "JSON keyword scoring";
            Streamlit -> "Question generation"; "Question generation" -> "15 answers";
            "15 answers" -> "Two workers"; "Two workers" -> "Report + download"; }''')
        st.table([{'Technology': t, 'Role': r} for t, r in [
            ('Python + Streamlit', 'UI, navigation, forms, and session state'),
            ('PyPDF2', 'Read embedded text from PDF pages; no OCR'),
            ('JSON', '14 readable domain dictionaries and scoring bands'),
            ('requests', 'HTTP calls to Groq, Gemini, or Ollama'),
            ('ThreadPoolExecutor', 'Two background evaluation workers per interview session'),
            ('Text files + downloads', 'Question sets and final reports')]])
        st.page_link(st.session_state['page_ats'], label='Try the resume analyzer', icon='📄')
    elif step == stops[1]:
        st.subheader('Watch a resume become a weighted sum')
        sample_resume_download()
        st.write('Download the fictional resume, open the analyzer, select Python Backend, and upload it. '
                 'Enable “Show how it works” to see the exact extracted text, matched keywords, and arithmetic.')
        source_card('ATS/TextExtraction.py', 'extract_pdf_text')
        source_card('ATS/ScoreCalculator.py', 'ScoreCalculator')
        st.page_link(st.session_state['page_ats'], label='Open resume analyzer', icon='📄')
    elif step == stops[2]:
        st.subheader('Turn configuration into an AI request')
        st.write('Use Alex Morgan, Python Backend, and Beginner for the live demonstration. '
                 'The normal interview always requests 15 questions. The difficulty is chosen at setup; it does not adapt mid-interview.')
        source_card('YourInterviewer/Geminiapi.py', 'ask_llm')
        source_card('YourInterviewer/Geminiapi.py', 'call_llm_with_fallback')
        st.page_link(st.session_state['page_interview'], label='Open or resume interview', icon='🎙️')
    elif step == stops[3]:
        st.subheader('Continue while evaluation runs')
        st.write('Submit one or two answers live. Each answer becomes a future in a pool of two workers. '
                 'Workers return evaluation records without changing the interview history. '
                 'The report stage waits for the remaining results and records them in question order.')
        st.code('setup → interview (15 submissions) → collect results → report', language=None)
        source_card('YourInterviewer/interview_agent.py', 'evaluate_answer_for_background')
        st.caption('Session state belongs to the browser connection. Reloading or restarting the server can lose an unfinished interview.')
        st.page_link(st.session_state['page_interview'], label='Return to active interview', icon='🎙️')
    else:
        st.subheader('Inspect a completed run')
        render_recorded_example()
        source_card('YourInterviewer/interview_agent.py', 'generate_final_report')
        st.write('The report includes each question, answer, model feedback, extracted score, total, and average. '
                 'Downloads stay useful even when the host cannot retain local files.')
        st.caption('Hosting: Streamlit Community Cloud. Cloud keys belong in hosting secrets. '
                   'Ollama on your laptop is not reachable through the hosted server’s localhost. '
                   'Free hosting can sleep; open the application before a presentation.')
    st.divider()
    st.write('Explore freely, or follow the stops from left to right. The tour does not submit answers or call an AI provider.')
