"""Capture actual model output using the application's generation/evaluation paths.

Run --generate, supply 15 fictional answers in a JSON list, then run --answers.
Failures never replace a previously valid published example.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from YourInterviewer.Geminiapi import ask_llm
from YourInterviewer.app import parse_questions
from YourInterviewer.interview_agent import MockInterviewAgent

local=ROOT/'artifacts/local'
local.mkdir(parents=True,exist_ok=True)
parser=argparse.ArgumentParser()
parser.add_argument('--generate',action='store_true')
parser.add_argument('--answers',type=Path)
args=parser.parse_args()
if args.generate:
    trace=[]
    raw=ask_llm('Python Backend','Beginner',trace=trace)
    questions=parse_questions(raw)
    if raw.startswith('❌') or len(questions)<15:
        raise SystemExit('Generation failed or returned fewer than 15 questions. No example published.')
    data={'questions':questions[:15],'generation_trace':trace}
    (local/'capture_questions.json').write_text(json.dumps(data,indent=2))
    print(json.dumps(data,indent=2),flush=True)
elif args.answers:
    data=json.loads((local/'capture_questions.json').read_text())
    answers=json.loads(args.answers.read_text())
    if len(answers)!=15 or not all(isinstance(a,str) and a.strip() for a in answers):
        raise SystemExit('Supply exactly 15 nonempty fictional answers.')
    agent=MockInterviewAgent('Alex Morgan (fictional)')
    checkpoint_path=local/'capture_checkpoint.json'
    checkpoint=json.loads(checkpoint_path.read_text()) if checkpoint_path.exists() else {}
    if checkpoint.get('questions') != data['questions'] or checkpoint.get('answers') != answers:
        checkpoint={'questions':data['questions'],'answers':answers,'records':[]}
    for record in checkpoint['records']:
        agent.record_evaluation(record)
    # Submit like a human-paced interview. The application still uses two workers;
    # waiting between submissions avoids overloading a single local model slot.
    with ThreadPoolExecutor(max_workers=2) as pool:
        for index in range(len(agent.history),15):
            record=pool.submit(agent.evaluate_answer_for_background,'Python Backend',
                               data['questions'][index],answers[index]).result()
            if record['evaluation'].startswith('❌'):
                raise SystemExit(f'Question {index+1} evaluation failed. No example published; successful results checkpointed.')
            agent.record_evaluation(record)
            checkpoint['records']=agent.history
            checkpoint_path.write_text(json.dumps(checkpoint,indent=2))
            print(f'Completed evaluation {index+1}/15, score {record["score"]}',flush=True)
    report=agent.generate_final_report()
    data.update(schema_version=1,recorded_at=datetime.now(timezone.utc).isoformat(),candidate=agent.student_name,
                domain='Python Backend',difficulty='Beginner',evaluations=agent.history,report=report,
                notes='Real model generation and evaluations. Candidate answers supplied for this fictional demonstration.',
                local_thinking_setting=os.getenv('OLLAMA_THINK','model default'))
    destination=ROOT/'demo/recorded_interview.json'
    destination.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
    (ROOT/'demo/recorded_interview_report.txt').write_text(report)
    print('Published completed recorded example:',destination,flush=True)
else:
    parser.error('Use --generate or --answers PATH')
