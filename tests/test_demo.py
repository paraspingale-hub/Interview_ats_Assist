import io
import json
from concurrent.futures import Future
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests
from PyPDF2 import PdfWriter
from streamlit.testing.v1 import AppTest

from ATS.ScoreCalculator import ScoreCalculator, JsonSelctor
from ATS.TextExtraction import extract_pdf_text
from YourInterviewer import Geminiapi as api
from YourInterviewer import app as interview_ui
from YourInterviewer.interview_agent import MockInterviewAgent
from YourInterviewer import report_generator as files

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS = '\n'.join(f'{i}. Explain Python backend concept number {i}?' for i in range(1,16))


def test_provider_fallback_trace_is_safe_and_local(monkeypatch):
    monkeypatch.setenv('ENABLE_OLLAMA', 'false')
    monkeypatch.setattr(api, 'call_groq', Mock(side_effect=RuntimeError('secret-key-in-url')))
    monkeypatch.setattr(api, 'call_gemini', lambda p: 'Score: 7/10')
    trace=[]
    assert api.evaluate_with_gemini('answer', trace=trace) == 'Score: 7/10'
    assert [r['status'] for r in trace] == ['failed', 'completed']
    assert 'secret' not in json.dumps(trace)
    other=[]
    api.ask_llm('Python', 'Beginner', trace=other)
    assert other is not trace and len(trace) == 2


def test_provider_errors_never_echo_response_or_exception(monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY', 'private')
    monkeypatch.setenv('GEMINI_API_KEY', 'private')
    monkeypatch.setenv('ENABLE_OLLAMA', 'false')
    monkeypatch.setattr(api, 'sleep', lambda *_: None)
    monkeypatch.setattr(api.requests, 'post', Mock(return_value=Mock(status_code=429, headers={'retry-after': '1'}, text='private')))
    message=api.call_llm_with_fallback('test')
    assert 'rate limit' in message and 'private' not in message
    monkeypatch.setattr(api.requests, 'post', Mock(side_effect=requests.Timeout('private')))
    assert 'private' not in api.call_llm_with_fallback('test')


def test_groq_retries_rate_limit_once(monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY', 'private')
    sleeps = []
    monkeypatch.setattr(api, 'sleep', sleeps.append)
    limited = Mock(status_code=429, headers={'retry-after': '2'})
    success = Mock(status_code=200)
    success.json.return_value = {'choices': [{'message': {'content': 'Ready'}}]}
    request = Mock(side_effect=[limited, success])
    monkeypatch.setattr(api.requests, 'post', request)
    assert api.call_groq('test') == 'Ready'
    assert sleeps == [2.0]
    assert request.call_count == 2


def test_missing_keys_cloud_does_not_call_ollama(monkeypatch):
    monkeypatch.delenv('GROQ_API_KEY', raising=False)
    monkeypatch.delenv('GEMINI_API_KEY', raising=False)
    monkeypatch.setenv('ENABLE_OLLAMA','false')
    request=Mock(); monkeypatch.setattr(api.requests,'post',request)
    assert api.ask_llm('Python','Beginner').startswith('❌')
    request.assert_not_called()


def test_retired_groq_model_uses_supported_replacement(monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY', 'private')
    monkeypatch.setenv('GROQ_MODEL', 'llama-3.1-8b-instant')
    monkeypatch.setenv('ENABLE_OLLAMA', 'false')
    reply = Mock(status_code=200)
    reply.json.return_value = {'choices': [{'message': {'content': '1. A valid question?'}}]}
    request = Mock(return_value=reply)
    monkeypatch.setattr(api.requests, 'post', request)
    trace = []
    assert api.call_llm_with_fallback('test', trace=trace) == '1. A valid question?'
    assert request.call_args.kwargs['json']['model'] == 'openai/gpt-oss-20b'
    assert trace[0]['model'] == 'openai/gpt-oss-20b'


def test_pdf_and_scoring_contract():
    with (ROOT/'demo/fictional_resume.pdf').open('rb') as f: text=extract_pdf_text(f)
    assert 'Alex Morgan' in text
    result=ScoreCalculator(text.split(),JsonSelctor('Python Backend'))
    assert result['total_score'] == sum(r['weight'] for r in result['matched_skills'])
    with pytest.raises(Exception): extract_pdf_text(io.BytesIO(b'not a PDF'))
    writer=PdfWriter();writer.add_blank_page(300,300);stream=io.BytesIO();writer.write(stream)
    assert not extract_pdf_text(stream).strip()


def test_filename_safety_and_uniqueness(tmp_path,monkeypatch):
    monkeypatch.setattr(files,'REPORTS_DIRECTORY',tmp_path)
    monkeypatch.setattr(files,'QUESTIONS_DIRECTORY',tmp_path)
    one=Path(files.save_report('../../Alex / Morgan','report'))
    two=Path(files.save_report('../../Alex / Morgan','report'))
    assert one.parent == tmp_path and two.parent == tmp_path and one != two
    q=Path(files.save_questions('Alex','Python','Beginner',['Question?']))
    assert q.read_text() == files.format_questions('Alex','Python','Beginner',['Question?'])


def button(at,label):
    return next(b for b in at.button if b.label == label)


def start(at,name='Alex Morgan'):
    at.run()
    at.text_input[0].set_value(name)
    at.text_input[1].set_value('Python Backend')
    button(at,'Start Interview').click().run()
    assert not at.exception
    return at


@pytest.fixture
def fake_provider(monkeypatch):
    calls=[]
    def respond(prompt):
        calls.append(prompt)
        return QUESTIONS if prompt.startswith('Generate 15') else 'Score: 7/10\nEvaluation: Test response.'
    monkeypatch.setattr(api,'call_groq',respond)
    return calls


def test_full_interview_downloads_when_disk_fails(monkeypatch,fake_provider):
    def fail(*a,**k): raise OSError('private/path')
    monkeypatch.setattr(interview_ui,'save_questions',fail)
    monkeypatch.setattr(interview_ui,'save_report',fail)
    at=start(AppTest.from_string('from YourInterviewer.app import main\nmain()',default_timeout=20))
    # Explanations do not regenerate or advance the interview.
    at.toggle[0].set_value(True).run()
    assert len(fake_provider) == 1 and at.session_state.current_q_index == 0
    for i in range(15):
        at.text_area[0].set_value(f'Answer {i+1}: Python uses functions and objects.')
        button(at,'Submit Answer & Continue').click().run()
        assert not at.exception
    assert at.session_state.stage == 'report'
    assert len(at.session_state.agent.history) == 15
    assert at.session_state.agent.total_score == 105
    assert '7.00/10' in at.session_state.final_report
    assert [r['answer'].split(':')[0] for r in at.session_state.agent.history] == [f'Answer {i}' for i in range(1,16)]
    assert len(at.get('download_button')) == 2
    at.run()
    assert len(fake_provider) == 16 and len(at.session_state.agent.history) == 15
    assert at.warning
    at.session_state.evaluation_executor.shutdown()


def test_malformed_generation_stays_in_setup(monkeypatch):
    monkeypatch.setattr(api,'call_groq',lambda p:'1. Only one question is available?')
    at=AppTest.from_string('from YourInterviewer.app import main\nmain()').run()
    at.text_input[0].set_value('Alex');at.text_input[1].set_value('Python')
    button(at,'Start Interview').click().run()
    assert at.session_state.stage == 'setup' and at.error
    at.session_state.evaluation_executor.shutdown()


def test_sessions_are_independent(monkeypatch,fake_provider,tmp_path):
    monkeypatch.setattr(files,'QUESTIONS_DIRECTORY',tmp_path)
    a=start(AppTest.from_string('from YourInterviewer.app import main\nmain()'),'Alex')
    b=start(AppTest.from_string('from YourInterviewer.app import main\nmain()'),'Sam')
    a.text_area[0].set_value('Alex answer');button(a,'Submit Answer & Continue').click().run()
    assert a.session_state.current_q_index == 1 and b.session_state.current_q_index == 0
    assert b.session_state.submitted_answers == {} and b.session_state.agent.history == []
    assert a.session_state.run_id != b.session_state.run_id
    for at in (a,b): at.session_state.evaluation_executor.shutdown()


def test_home_and_tour_render():
    at=AppTest.from_file(str(ROOT/'app.py'),default_timeout=15).run()
    assert not at.exception
    at=AppTest.from_string("""
import streamlit as st
from YourInterviewer.walkthrough import render_walkthrough
st.session_state['page_ats']=st.Page(lambda: None,title='ATS',url_path='ats')
st.session_state['page_interview']=st.Page(lambda: None,title='Interview',url_path='interview')
st.navigation([st.Page(render_walkthrough,title='Tour',default=True),st.session_state['page_ats'],st.session_state['page_interview']]).run()
""", default_timeout=15).run()
    assert not at.exception
    for stop in ['Resume pipeline','AI requests','Background work','Reports & deployment']:
        at.radio(key='tour_stop').set_value(stop).run()
        assert not at.exception


def test_report_orders_futures_retains_failed_answer_and_records_once(monkeypatch):
    monkeypatch.setattr(interview_ui, 'save_report', lambda *a: 'ignored.txt')
    first=Future();first.set_exception(RuntimeError('private-url'))
    second=Future();second.set_result({'topic':'Python','question':'Second question?',
                                      'answer':'second answer','evaluation':'Score: 6/10','score':6,'trace':[]})
    at=AppTest.from_string('from YourInterviewer.app import main\nmain()').run()
    at.session_state.stage='report'
    at.session_state.agent=MockInterviewAgent('Alex')
    at.session_state.domain='Python'
    at.session_state.questions_list=['First question?','Second question?']
    at.session_state.submitted_answers={0:'first answer',1:'second answer'}
    at.session_state.pending_evaluations={1:second,0:first}
    at.run()
    assert not at.exception
    assert [r['question'] for r in at.session_state.agent.history] == ['First question?','Second question?']
    assert at.session_state.agent.history[0]['answer'] == 'first answer'
    assert 'private-url' not in at.session_state.final_report
    at.run()
    assert len(at.session_state.agent.history) == 2
    at.session_state.evaluation_executor.shutdown()


def test_tour_does_not_mutate_existing_interview():
    at=AppTest.from_string("""
import streamlit as st
from YourInterviewer.walkthrough import render_walkthrough
st.session_state['page_ats']=st.Page(lambda: None,title='ATS',url_path='ats')
st.session_state['page_interview']=st.Page(lambda: None,title='Interview',url_path='interview')
st.navigation([st.Page(render_walkthrough,title='Tour',default=True),st.session_state['page_ats'],st.session_state['page_interview']]).run()
""").run()
    agent=MockInterviewAgent('Existing candidate')
    agent.record_evaluation({'score':8,'answer':'preserve this'})
    at.session_state.agent=agent
    at.session_state.stage='interview'
    at.session_state.current_q_index=3
    at.session_state.submitted_answers={0:'preserve this'}
    for stop in ['Resume pipeline','AI requests','Background work','Reports & deployment','Purpose']:
        at.radio(key='tour_stop').set_value(stop).run()
        assert not at.exception
        assert at.session_state.current_q_index == 3
        assert at.session_state.stage == 'interview'
        assert at.session_state.agent.history == [{'score':8,'answer':'preserve this'}]
        assert at.session_state.submitted_answers == {0:'preserve this'}


def test_ollama_thinking_is_opt_in_configuration(monkeypatch):
    response=Mock(status_code=200)
    response.json.return_value={'response':'Hello'}
    post=Mock(return_value=response)
    monkeypatch.setattr(api.requests,'post',post)
    monkeypatch.delenv('OLLAMA_THINK',raising=False)
    assert api.call_ollama('Hi') == 'Hello'
    assert 'think' not in post.call_args.kwargs['json']
    monkeypatch.setenv('OLLAMA_THINK','false')
    api.call_ollama('Hi')
    assert post.call_args.kwargs['json']['think'] is False


def test_partial_report_rerun_does_not_duplicate_recorded_results(monkeypatch):
    monkeypatch.setattr(interview_ui,'save_report',lambda *a:'ignored.txt')
    record={'topic':'Python','question':'First?','answer':'A','evaluation':'Score: 8/10','score':8,'trace':[]}
    agent=MockInterviewAgent('Alex');agent.record_evaluation(record)
    future=Future();future.set_result(record)
    at=AppTest.from_string('from YourInterviewer.app import main\nmain()').run()
    at.session_state.stage='report'
    at.session_state.agent=agent
    at.session_state.domain='Python'
    at.session_state.questions_list=['First?']
    at.session_state.pending_evaluations={0:future}
    at.session_state.recorded_question_indices={0}
    at.run()
    assert not at.exception
    assert at.session_state.agent.total_score == 8
    assert len(at.session_state.agent.history) == 1
    at.session_state.evaluation_executor.shutdown()


def test_ats_explanation_toggle_preserves_result(monkeypatch):
    import ATS.TextExtraction as ats
    pdf=(ROOT/'demo/fictional_resume.pdf').read_bytes()
    monkeypatch.setattr(ats.st,'file_uploader',lambda *a,**k:io.BytesIO(pdf))
    monkeypatch.setattr(ats.st,'selectbox',lambda *a,**k:'Python Backend')
    scorer=Mock(wraps=ScoreCalculator)
    monkeypatch.setattr(ats,'ScoreCalculator',scorer)
    at=AppTest.from_string('from YourInterviewer.walkthrough import explanation_toggle\nfrom ATS.TextExtraction import render_ats_analyzer\nexplanation_toggle()\nrender_ats_analyzer()').run()
    assert not at.exception
    first_args=scorer.call_args
    first_metrics=[m.value for m in at.markdown if 'metric-val' in m.value]
    at.toggle[0].set_value(True).run()
    assert not at.exception
    assert scorer.call_args == first_args
    assert [m.value for m in at.markdown if 'metric-val' in m.value] == first_metrics


def test_numbered_question_parser_handles_indent_without_changing_count():
    questions=interview_ui.parse_questions('   1. What is a Python dictionary?\n2. Explain exception handling.\nHeading')
    assert questions == ['What is a Python dictionary?','Explain exception handling.']


def test_recorded_example_is_complete_and_report_matches():
    data = json.loads((ROOT / 'demo/recorded_interview.json').read_text())
    answers = json.loads((ROOT / 'demo/fictional_answers.json').read_text())
    assert len(data['questions']) == len(data['evaluations']) == len(answers) == 15
    assert any(t['status'] == 'completed' for t in data['generation_trace'])
    agent = MockInterviewAgent(data['candidate'])
    for question, answer, record in zip(data['questions'], answers, data['evaluations']):
        assert record['question'] == question and record['answer'] == answer
        assert record['evaluation'] and not record['evaluation'].startswith('❌')
        assert record['score'] == agent.extract_score(record['evaluation'])
        assert any(t['status'] == 'completed' for t in record['trace'])
        assert all(set(t) == {'provider', 'model', 'status', 'seconds'} for t in record['trace'])
        agent.record_evaluation(record)
    assert agent.generate_final_report() == data['report']
    assert data['report'] == (ROOT / 'demo/recorded_interview_report.txt').read_text()
