#!/usr/bin/env python3
"""Freeze Experiment 013-P1 pre-generation bytes once. Run from repo root."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
import hashlib, json, subprocess

repo=Path.cwd()
s='studies/001-bicycle-rental/'
e=s+'experiments/013/'
inputs=[
 e+'inputs/task_request.md',
 'AGENTS.md',
 'docs/research_principles.md',
 s+'experiments/013_plan.md',
 e+'inputs/prior_knowledge.md',
 e+'inputs/prior_knowledge.json',
 e+'inputs/exposure_ledger.json',
 s+'evaluations/013_protocol.md',
 s+'evaluations/013_cases.json',
 s+'evaluations/013_baselines.md',
 s+'models/schema/business_model_v1.json',
 e+'inputs/generator_prompt.md',
]
support=[
 e+'evaluator_prompt.md',e+'pre_freeze_notes.md',e+'freeze_inputs.py',
 s+'experiments/check013.py',
]
original_sources=['ROADMAP.md','docs/research_principles.md','AGENTS.md',s+'README.md',s+'research_plan.md',s+'research_log.md',s+'experiments/013_plan.md',s+'reports/M0_findings.md',s+'reports/M1_summary.md',s+'reports/M2_experiment012.md',s+'evidence/source_catalog.json',s+'experiments/experiment012.py',s+'results/012/manifest.json']
def digest(b): return hashlib.sha256(b).hexdigest()
def record(path,b): return {'path':path,'bytes':len(b),'sha256':digest(b)}
def file_record(path): return record(path,(repo/path).read_bytes())
def write_new(path,data):
    with (repo/path).open('x',encoding='utf-8') as f:
        json.dump(data,f,ensure_ascii=False,indent=2)
        f.write('\n')
if any((repo/(s+'models/v0/'+f)).exists() for f in ['model.json','model.md','model.puml']):
    raise SystemExit('candidate already exists; refuse freeze')
if (repo/(e+'freeze.json')).exists() or (repo/(e+'input_manifest.json')).exists():
    raise SystemExit('freeze or input manifest already exists; refuse overwrite')
tree=subprocess.check_output(['git','rev-parse','HEAD^{tree}']).decode().strip()
assert tree=='ee3e4124d51482f4a104f6f30d6c83937354c408',tree
source_files=[record(path,subprocess.check_output(['git','show','HEAD:'+path])) for path in original_sources]
manifest={'protocol':'013-P1','source_commit':'dd4ebe501a853195d49d9b9f48339e81d95ed667','source_tree':tree,'generator_input_files':[file_record(path) for path in inputs],'source_files':source_files,'source_files_note':'baseline Git snapshot; not sent as additional V0 knowledge. Source version of 013_plan.md is the original preparation template, distinct from the fixed detail plan.'}
write_new(e+'input_manifest.json',manifest)
freeze={'protocol':'013-P1','experiment_id':'013','timestamp_jst':datetime.now(timezone(timedelta(hours=9))).isoformat(),'candidate_existed_at_freeze':False,'source_commit':manifest['source_commit'],'source_tree':tree,'stage':'PRE_GENERATION','generation_conditions':{'candidate_count':1,'context':'fresh isolated agent; only listed inputs; no inherited conversation','model':'inherit active model; exact API snapshot not exposed','seed':'not_exposed','temperature':'not_exposed','token_budget':'not_exposed','actual_cost':'not_exposed','time_limit_minutes':20,'max_variables':36,'max_relations':28,'max_complexity_cards':8,'selection':'none','external_research':'not_permitted','evaluation_context':'separate fresh agent plus deterministic checker'},'files':[file_record(p) for p in inputs+support+[e+'input_manifest.json']]}
write_new(e+'freeze.json',freeze)
print('freeze',freeze['timestamp_jst'],'files',len(freeze['files']),'manifest_sha256',digest((repo/(e+'freeze.json')).read_bytes()))
