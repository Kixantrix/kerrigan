"""Offline synthetic provider; never connects to the operational model server."""
import subprocess
import json

import pytest

from benchmarks.michael.replay_trial import api


def test_local_condition_tool_loop_and_unknown_usage_offline():
    script = """
import assert from 'node:assert/strict';
import {localLoop,validateLocalCondition,LOCAL_LIMITS} from './benchmarks/michael/local_transport/local_inference.mjs';
const condition={endpoint:'http://127.0.0.1:9876/v1',synthetic:true,model:'synthetic-only',
 limits:LOCAL_LIMITS,requestSeconds:2,windowStartMs:0,windowEndMs:3600000,
 concurrency:1,grading:'after-window-release'};
assert.throws(()=>validateLocalCondition({...condition,endpoint:'http://example.test/v1'}),/endpoint/);
assert.throws(()=>validateLocalCondition({...condition,concurrency:2}),/condition/);
const records=[],calls=[];let requests=0,boundaries=0,sessionId;
await assert.rejects(()=>localLoop({condition,prompt:'synthetic',tools:[],signal:new AbortController().signal,
 clock:()=>1000,boundary:async()=>{boundaries++},record:r=>records.push(r),
 execute:async(id,args)=>{calls.push(args);return {exitCode:0}},
 fetcher:async(url,options)=>{
  const body=JSON.parse(options.body);assert.equal(body.max_tokens,16384);
  if(!requests)sessionId=options.headers['x-mtplx-session-id'];
  assert.match(sessionId,/^mbr3-synthetic-[0-9a-f-]{36}$/);
  assert.equal(options.headers['x-mtplx-session-id'],sessionId);
  if(requests)assert.equal(body.messages.at(-1).role,'tool');
  const message=requests++===0?{role:'assistant',content:null,tool_calls:[
   {type:'function',id:'tool-1',function:{name:'mb_action',arguments:'{"op":"read","path":"TASK.md"}'}}]}:
   {role:'assistant',content:'done'};
  return new Response(JSON.stringify({id:options.headers['x-mtplx-request-id'],model:'synthetic-only',
    choices:[{message}],usage:requests===1?{prompt_tokens:12,completion_tokens:3,total_tokens:15}:undefined}));
 }}),/ambiguous_native_fit/);
assert.equal(requests,2);assert.equal(boundaries,4);assert.equal(calls[0].op,'read');
assert.equal(records.filter(r=>r.type==='local_request_finished')[1].usage,null);
assert.equal(records.filter(r=>r.type==='local_request_finished')[0].usage.inputTokens,12);
assert(records.filter(r=>r.type==='local_request_started').every(r=>r.sessionId===sessionId));
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT,
                   check=True, timeout=10)


def test_local_identity_mismatch_and_busy_boundary_fail_before_tools():
    script = """
import assert from 'node:assert/strict';
import {localLoop,LOCAL_LIMITS} from './benchmarks/michael/local_transport/local_inference.mjs';
const condition={endpoint:'http://127.0.0.1:9876/v1',synthetic:true,model:'synthetic-only',
 limits:LOCAL_LIMITS,requestSeconds:2,windowStartMs:0,windowEndMs:3600000,
 concurrency:1,grading:'after-window-release'};
const base={condition,prompt:'synthetic',tools:[],signal:new AbortController().signal,clock:()=>1000,
 record:()=>{},execute:async()=>{throw Error('should never execute')}};
await assert.rejects(()=>localLoop({...base,boundary:async()=>{throw Error('ownership ambiguous')},
 fetcher:async()=>{throw Error('must not fetch')}}),/ownership ambiguous/);
const records=[];
await assert.rejects(()=>localLoop({...base,record:r=>records.push(r),boundary:async()=>{},
 fetcher:async()=>new Response(JSON.stringify({id:'wrong',model:'synthetic-only',choices:[]}))}),/identity/);
assert.equal(records.at(-1).type,'local_request_failed');
assert.equal(records.at(-1).reason,'local_response_identity_or_shape');
assert(records.at(-1).wallMs>=0);
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT,
                   check=True, timeout=10)


def test_local_unknown_or_invalid_usage_never_executes_generated_tools():
    script = """
import assert from 'node:assert/strict';
import {localLoop,LOCAL_LIMITS} from './benchmarks/michael/local_transport/local_inference.mjs';
const condition={endpoint:'http://127.0.0.1:9876/v1',synthetic:true,model:'synthetic-only',
 limits:LOCAL_LIMITS,requestSeconds:2,windowStartMs:0,windowEndMs:3600000,
 concurrency:1,grading:'after-window-release'};
const base={condition,prompt:'synthetic',tools:[],signal:new AbortController().signal,clock:()=>1000,
 record:()=>{},boundary:async()=>{},execute:async()=>{throw Error('must not execute')}};
for(const [usage,reason] of [[undefined,/ambiguous_native_fit/],
 [{prompt_tokens:-1,completion_tokens:2,total_tokens:1},/usage_shape/],
 [{prompt_tokens:1,completion_tokens:2,total_tokens:4},/context_budget/],
 [{prompt_tokens:3,completion_tokens:1,total_tokens:4,
   prompt_tokens_details:{cached_tokens:4}},/context_budget/],
 [{prompt_tokens:229377,completion_tokens:1,total_tokens:229378},/context_budget/]]) {
 await assert.rejects(()=>localLoop({...base,fetcher:async(url,options)=>new Response(JSON.stringify({
  id:options.headers['x-mtplx-request-id'],model:'synthetic-only',usage,
  choices:[{message:{role:'assistant',tool_calls:[{type:'function',id:'t',
    function:{name:'mb_action',arguments:'{"op":"read","path":"TASK.md"}'}}]}}]}))}),reason);
}
await assert.rejects(()=>localLoop({...base,prompt:'x'.repeat(65537),
 fetcher:async()=>{throw Error('must not request')}}),/context_budget/);
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT,
                   check=True, timeout=10)


def test_offline_window_health_projection_contention_and_background_workloads():
    script = """
import assert from 'node:assert/strict';
import {localWindow} from './benchmarks/michael/local_transport/local_window.mjs';
import {LOCAL_LIMITS} from './benchmarks/michael/local_transport/local_inference.mjs';
const condition={endpoint:'http://127.0.0.1:9876/v1',synthetic:true,model:'synthetic-only',
 limits:LOCAL_LIMITS,requestSeconds:2,windowStartMs:0,windowEndMs:3600000,
 concurrency:1,grading:'after-window-release'};
let active=0,pressureState='normal',generations=0;const events=[];
const makeWindow=()=>localWindow({condition,record:r=>events.push(r),clock:()=>1000,
 snapshot:()=>({memoryPressureFreePercent:45,memoryPressureState:pressureState,loadAverage:[4,3,2],
 heavyProcesses:[{name:'Gridiron',cpuPercent:60,residentBytes:2000000000}]}),
 fetcher:async(url,options)=>{
  assert(!url.includes('snapshot')&&!url.includes('flight'));
  if(url.endsWith('/health'))return new Response(JSON.stringify({ok:true,active_requests:active}));
  if(url.endsWith('/models'))return new Response(JSON.stringify({data:[{id:'synthetic-only'}]}));
  generations++;
  return new Response(JSON.stringify({id:options.headers['x-mtplx-request-id'],model:'synthetic-only',
   usage:{prompt_tokens:10,completion_tokens:1,total_tokens:11},
   choices:[{message:{role:'assistant',content:'done'}}]}));
 }});
let window=makeWindow();
const options={prompt:'synthetic',tools:[],signal:new AbortController().signal,
 execute:async()=>{throw Error('unexpected tool')}};
active=1;await assert.rejects(()=>window.run(options),/contention/);
active=0;
await assert.rejects(()=>window.run(options),/concurrency_denied/);
await window.release();window=makeWindow();
const result=await window.run(options);
assert.equal(result.status,'completed');
assert(events.some(r=>r.resources?.heavyProcesses[0].name==='Gridiron'));
const release=await window.release();
assert.equal(release.ownedRequestsDrained,true);assert.equal(release.ownRequestIds.length,1);
assert.equal(release.attempts.length,2);
await assert.rejects(()=>window.run({}),/concurrency_denied/);
pressureState='warning';window=makeWindow();
await assert.rejects(()=>window.run(options),/resource_pressure/);
assert.equal(generations,1);await window.release();
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT,
                   check=True, timeout=10)


def test_window_accepts_large_diagnostic_health_but_keeps_metadata_bounded():
    script = """
import assert from 'node:assert/strict';
import {localWindow,LOCAL_METADATA_BYTES} from './benchmarks/michael/local_transport/local_window.mjs';
import {LOCAL_LIMITS} from './benchmarks/michael/local_transport/local_inference.mjs';
const condition={endpoint:'http://127.0.0.1:9876/v1',synthetic:true,model:'synthetic-only',
 limits:LOCAL_LIMITS,requestSeconds:2,windowStartMs:0,windowEndMs:3600000,
 concurrency:1,grading:'after-window-release'};
let padding=76000;
const make=()=>localWindow({condition,record:()=>{},clock:()=>1000,
 snapshot:()=>({memoryPressureFreePercent:45,memoryPressureState:'normal',loadAverage:[1,1,1],heavyProcesses:[]}),
 fetcher:async url=>{
  if(url.endsWith('/health'))return new Response(JSON.stringify({ok:true,active_requests:0,diagnostics:'x'.repeat(padding)}));
  return new Response(JSON.stringify({data:[{id:'synthetic-only'}]}));
 }});
await make().boundary();
padding=LOCAL_METADATA_BYTES;
await assert.rejects(()=>make().boundary(),/local_metadata_overflow/);
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT,
                   check=True, timeout=10)


def test_multiple_tool_calls_in_one_response_run_in_order_each_charged():
    script = """
import assert from 'node:assert/strict';
import {localLoop,LOCAL_LIMITS} from './benchmarks/michael/local_transport/local_inference.mjs';
const condition={endpoint:'http://127.0.0.1:9876/v1',synthetic:true,model:'synthetic-only',
 limits:LOCAL_LIMITS,requestSeconds:2,windowStartMs:0,windowEndMs:3600000,
 concurrency:1,grading:'after-window-release'};
const call=i=>({id:'c'+i,type:'function',function:{name:'mb_action',arguments:JSON.stringify({op:'read',path:'f'+i})}});
const run=async(count,reply=()=>({ok:true}))=>{
 let turn=0;const executed=[];const bodies=[];const batches=[];
 const result=await localLoop({condition,prompt:'p',tools:[],signal:new AbortController().signal,
  boundary:async()=>{},record:e=>{if(e.type==='local_tool_batch')batches.push(e)},clock:()=>1000,
  execute:async(id,args)=>{executed.push([id,args.path]);return reply(id)},
  fetcher:async(url,options)=>{const body=JSON.parse(options.body);bodies.push(body);turn++;
   const message=turn===1?{role:'assistant',content:null,tool_calls:count<0?{bad:true}:Array.from({length:count},(_,i)=>call(i))}:
    {role:'assistant',content:'done'};
   return new Response(JSON.stringify({id:options.headers['x-mtplx-request-id'],model:'synthetic-only',
    usage:{prompt_tokens:10,completion_tokens:1,total_tokens:11},choices:[{message,finish_reason:'stop'}]}));}});
 return {result,executed,bodies,batches};
};
const two=await run(2);
assert.equal(two.result.status,'completed');
assert.deepEqual(two.executed,[['c0','f0'],['c1','f1']]);
assert.deepEqual(two.bodies[1].messages.slice(-2).map(m=>[m.role,m.tool_call_id]),[['tool','c0'],['tool','c1']]);
// v28: more calls than the v27 per-response cap of 8 all run, in call order, with matching ids.
const many=await run(12);
assert.equal(many.result.status,'completed');
assert.deepEqual(many.executed.map(e=>e[0]),Array.from({length:12},(_,i)=>'c'+i));
assert.deepEqual(many.bodies[1].messages.slice(-12).map(m=>[m.role,m.tool_call_id]),Array.from({length:12},(_,i)=>['tool','c'+i]));
assert.equal(many.batches.length,1);
assert.equal(many.batches[0].toolCalls,12);
assert.equal(many.batches[0].failures,0);
// Mixed success and error: a rejected call's error text goes back in its own tool message; the loop goes on.
const mixed=await run(4,id=>id==='c2'?{resultType:'failure',error:'denied',textResultForLlm:'denied: f2'}:{ok:true});
assert.equal(mixed.result.status,'completed');
assert.deepEqual(mixed.bodies[1].messages.slice(-4).map(m=>[m.tool_call_id,m.content]),
 [['c0','{"ok":true}'],['c1','{"ok":true}'],['c2','denied: f2'],['c3','{"ok":true}']]);
assert.equal(mixed.batches[0].failures,1);
// Budget accounting: each call is its own charged action; a budget cut-off inside a batch ends the attempt.
let charged=0;
await assert.rejects(()=>run(12,()=>{charged++;if(charged>9)throw new Error('broker_action_budget');return {ok:true}}),/broker_action_budget/);
assert.equal(charged,10);
// The disclosed v28 cap: 32 calls run, 33 stop the attempt.
assert.equal(LOCAL_LIMITS.toolCallsPerResponse,32);
assert.equal((await run(32)).executed.length,32);
await assert.rejects(()=>run(33),/local_parallel_tools_denied/);
// A non-array tool_calls is still a contract violation.
await assert.rejects(()=>run(-1),/local_tool_contract_denied/);
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT,
                   check=True, timeout=10)


def test_scratch_scan_timeout_is_a_distinct_missed_observation(tmp_path):
    slow = tmp_path / "slow-python"
    slow.write_text("#!/bin/sh\nsleep 5\n")
    slow.chmod(0o755)
    script = f"""
import assert from 'node:assert/strict';
import {{scratchState,SCAN}} from './benchmarks/michael/local_transport/scratch.mjs';
assert(SCAN.timeoutMs >= 10000 && SCAN.consecutiveMissesAllowed === 2);
assert.throws(()=>scratchState('{tmp_path}',[0,0],'{slow}',200),e=>e.scanTimeout===true&&/scratch_scan:.*ETIMEDOUT/.test(e.message));
assert.throws(()=>scratchState('{tmp_path}',[0,0],'{tmp_path}/missing-python',200),e=>e.scanTimeout!==true);
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT,
                   check=True, timeout=20)


def test_input_admission_keeps_byte_cap_and_records_token_heuristic_only():
    script = """
import assert from 'node:assert/strict';
import {localLoop,LOCAL_LIMITS} from './benchmarks/michael/local_transport/local_inference.mjs';
assert.equal(LOCAL_LIMITS.inputBytes,65536);
const condition={endpoint:'http://127.0.0.1:9876/v1',synthetic:true,model:'synthetic-only',
 limits:LOCAL_LIMITS,requestSeconds:2,windowStartMs:0,windowEndMs:3600000,
 concurrency:1,grading:'after-window-release'};
const run=async(toolResultBytes,reportedInput)=>{
 let turn=0;const started=[];
 const result=await localLoop({condition,prompt:'p',tools:[],signal:new AbortController().signal,
  boundary:async()=>{},record:e=>{if(e.type==='local_request_started')started.push(e)},clock:()=>1000,
  execute:async()=>({data:'x'.repeat(toolResultBytes)}),
  fetcher:async(url,options)=>{turn++;
   const message=turn===1?{role:'assistant',content:null,tool_calls:[{id:'c',type:'function',
     function:{name:'mb_action',arguments:'{}'}}]}:{role:'assistant',content:'done'};
   return new Response(JSON.stringify({id:options.headers['x-mtplx-request-id'],model:'synthetic-only',
    usage:{prompt_tokens:reportedInput,completion_tokens:1,total_tokens:reportedInput+1},
    choices:[{message,finish_reason:'stop'}]}));}});
 return {result,started};
};
const ok=await run(1000,500);
assert.equal(ok.result.status,'completed');
assert(Number.isSafeInteger(ok.started[1].inputTokenHeuristic) && /unverified heuristic/.test(ok.started[1].inputEstimate));
// A low heuristic never admits input beyond the byte cap.
await assert.rejects(()=>run(70000,500),/local_context_budget/);
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT,
                   check=True, timeout=20)


def test_empirical_v13_input_bound_admits_larger_input_and_stops_on_native_guards():
    script = """
import assert from 'node:assert/strict';
import {localLoop,LOCAL_LIMITS} from './benchmarks/michael/local_transport/local_inference.mjs';
const base={endpoint:'http://127.0.0.1:9876/v1',synthetic:true,model:'synthetic-only',
 limits:LOCAL_LIMITS,requestSeconds:2,windowStartMs:0,windowEndMs:3600000,
 concurrency:1,grading:'after-window-release'};
const run=async(condition,toolResultBytes,tokens,records=[])=>{
 let turn=0;
 return localLoop({condition,prompt:'p',tools:[],signal:new AbortController().signal,
  boundary:async()=>{},record:r=>records.push(r),clock:()=>1000,execute:async()=>({data:'x'.repeat(toolResultBytes)}),
  fetcher:async(url,options)=>{turn++;const bytes=Buffer.byteLength(options.body);
   const message=turn===1?{role:'assistant',content:null,tool_calls:[{id:'c',type:'function',
     function:{name:'mb_action',arguments:'{}'}}]}:{role:'assistant',content:'done'};
   const prompt=tokens(bytes);
   return new Response(JSON.stringify({id:options.headers['x-mtplx-request-id'],model:'synthetic-only',
    usage:{prompt_tokens:prompt,completion_tokens:1,total_tokens:prompt+1},choices:[{message,finish_reason:'stop'}]}));}});
};
const v13={...base,inputBound:'empirical-v13'};
assert.equal((await run(v13,90000,b=>Math.floor(b*0.4))).status,'completed');
await assert.rejects(()=>run(base,90000,b=>Math.floor(b*0.4)),/local_context_budget/);
await assert.rejects(()=>run(v13,99000,b=>Math.floor(b*0.4)),/local_context_budget/);
await assert.rejects(()=>run(v13,1000,b=>Math.floor(b*0.99)),/local_context_budget/);
await assert.rejects(()=>run(v13,90000,()=>172033),/local_context_budget/);
const v13c={...base,inputBound:'empirical-v13c'};
assert.equal((await run(v13c,120000,b=>Math.floor(b*0.4))).status,'completed');
await assert.rejects(()=>run(v13,120000,b=>Math.floor(b*0.4)),/local_context_budget/);
await assert.rejects(()=>run(v13c,132000,b=>Math.floor(b*0.4)),/local_context_budget/);
const v14={...base,inputBound:'empirical-v14'};
assert.equal((await run(v14,190000,b=>Math.floor(b*0.4))).status,'completed');
await assert.rejects(()=>run(v14,197000,b=>Math.floor(b*0.4)),/local_context_budget/);
await assert.rejects(()=>run(v14,150000,()=>172033),/local_context_budget/);
await assert.rejects(()=>run(v14,1000,b=>Math.floor(b*0.99)),/local_context_budget/);
// v15: same byte cap and native stop; the ratio is advisory and flagged, never a stop.
const v15={...base,inputBound:'empirical-v15'},flagged=[];
assert.equal((await run(v15,1000,b=>Math.floor(b*0.99),flagged)).status,'completed');
assert.ok(flagged.some(r=>r.type==='local_ratio_advisory_exceedance'&&r.ratio>r.limit));
assert.ok(flagged.find(r=>r.type==='local_request_finished').reasoningChannel);
await assert.rejects(()=>run(v15,150000,()=>172033),/local_native_admission_stop/);
await assert.rejects(()=>run(v15,197000,b=>Math.floor(b*0.4)),/local_context_budget/);
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT,
                   check=True, timeout=20)


def test_local_own_response_native_timings_ignore_derived_defaults_and_preserve_caps():
    script = """
import assert from 'node:assert/strict';
import {localLoop,LOCAL_LIMITS} from './benchmarks/michael/local_transport/local_inference.mjs';
const condition={endpoint:'http://127.0.0.1:9876/v1',synthetic:true,model:'synthetic-only',
 limits:LOCAL_LIMITS,requestSeconds:2,windowStartMs:0,windowEndMs:3600000,
 concurrency:1,grading:'after-window-release'};
for(const native of [undefined,{prompt_eval_time_s:2,new_prefill_tokens:10,cached_tokens:20,
 prefill_compute_tok_s:5,decode_elapsed_s:3,decode_tok_s:4}]) {
 const records=[];let time=0;
 const result=await localLoop({condition,prompt:'synthetic',tools:[],signal:new AbortController().signal,
  clock:()=>1000,monotonic:()=>{time+=1000;return time},boundary:async()=>{},
  execute:async()=>{throw Error('length-capped tool must not execute')},record:r=>records.push(r),
  fetcher:async(url,options)=>new Response(JSON.stringify({id:options.headers['x-mtplx-request-id'],
   model:'synthetic-only',usage:{prompt_tokens:30,completion_tokens:12,total_tokens:42,
    completion_tokens_details:{reasoning_tokens:8}},mtplx_stats:native,
   timings:{prompt_ms:0,predicted_ms:0},choices:[{finish_reason:'length',message:{role:'assistant',
    tool_calls:[{type:'function',id:'t',function:{name:'mb_action',arguments:'{}'}}]}}]}))});
 assert.equal(result.status,'output-cap');
 const receipt=records.find(r=>r.type==='local_request_finished');
 assert.equal(receipt.wallMs,1000);assert.equal(receipt.tokensPerSecond,12);
 assert.equal(receipt.usage.reasoningTokens,8);
 assert.equal(receipt.prefillSeconds,native?2:null);
 assert.equal(receipt.decodeTokensPerSecond,native?4:null);
 assert.equal(receipt.nativeStats.ttft_s,null);
}
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT,
                   check=True, timeout=10)


def test_local_real_http_stub_tool_loop_and_deadline_release():
    script = """
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {localWindow} from './benchmarks/michael/local_transport/local_window.mjs';
import {LOCAL_LIMITS} from './benchmarks/michael/local_transport/local_inference.mjs';
let active=0,requests=0,stall=false,invalid=false,sessionId;const ids=new Set();
const server=createServer((req,res)=>{
 const reply=value=>{res.setHeader('content-type','application/json');res.end(JSON.stringify(value))};
 if(req.url==='/health')return reply({ok:true,active_requests:active});
 if(req.url==='/v1/models')return reply({data:[{id:'synthetic-only'}]});
 assert.equal(req.url,'/v1/chat/completions');
 assert.equal(req.method,'POST');
 const id=req.headers['x-mtplx-request-id'];
 assert(!ids.has(id));ids.add(id);
 const parts=[];
 req.on('data',part=>parts.push(part));
 req.on('end',()=>{
  const body=JSON.parse(Buffer.concat(parts));requests++;
  assert.equal(body.model,'synthetic-only');
  assert.equal(body.max_tokens,16384);
  if(stall) {
   active++;res.once('close',()=>{active--});return;
  }
  if(invalid)return res.end('PRIVATE_SENTINEL not JSON');
  if(requests===1)sessionId=req.headers['x-mtplx-session-id'];
  assert.equal(req.headers['x-mtplx-session-id'],sessionId);
  const message=requests===1?{role:'assistant',content:null,tool_calls:[
   {type:'function',id:'t',function:{name:'mb_action',arguments:'{"op":"read","path":"TASK.md"}'}}]}:
   {role:'assistant',content:'done'};
  if(requests===2)assert.equal(body.messages.at(-1).role,'tool');
  reply({id,model:'synthetic-only',choices:[{message,finish_reason:requests===1?'tool_calls':'stop'}],
   usage:{prompt_tokens:20,completion_tokens:4,total_tokens:24}});
 });
});
await new Promise((resolve,reject)=>{server.once('error',reject);server.listen(0,'127.0.0.1',resolve)});
try {
 const port=server.address().port;assert.notEqual(port,8000);
 const now=Date.now();
 const condition={endpoint:`http://127.0.0.1:${port}/v1`,synthetic:true,model:'synthetic-only',
  limits:LOCAL_LIMITS,requestSeconds:2,windowStartMs:now-1000,windowEndMs:now+60000,
  concurrency:1,grading:'after-window-release'};
 const events=[];let actions=0;
 const makeWindow=condition=>localWindow({condition,record:r=>events.push(r),
  snapshot:()=>({memoryPressureFreePercent:45,memoryPressureState:'normal',
   loadAverage:[1,1,1],heavyProcesses:[]})});
 let window=makeWindow(condition);
 const options={prompt:'synthetic',tools:[],signal:new AbortController().signal,
  execute:async(id,args)=>{actions++;assert.equal(args.path,'TASK.md');return {text:'synthetic task'}}};
 assert.equal((await window.run(options)).status,'completed');
 assert.equal(actions,1);assert.equal(requests,2);
 assert.equal((await window.release()).ownedRequestsDrained,true);
 stall=true;window=makeWindow({...condition,requestSeconds:0.0255});
 await assert.rejects(()=>window.run(options),error=>error.name==='TimeoutError');
 await assert.rejects(()=>window.run(options),/concurrency_denied/);
 const release=await window.release();
 assert.equal(release.ownedRequestsDrained,true);assert.equal(active,0);
 assert.equal(release.ownRequestIds.length,1);
 assert.equal(release.attempts.at(-1).reason,'deadline');
 assert.equal(release.attempts.at(-1).usage,undefined);
 assert.equal(actions,1);assert.equal(requests,3);
 stall=false;invalid=true;window=makeWindow(condition);
 await assert.rejects(()=>window.run(options),/local_response_json_invalid/);
 const invalidRelease=await window.release();
 assert.equal(invalidRelease.attempts.at(-1).reason,'local_response_json_invalid');
 assert(!JSON.stringify(events).includes('PRIVATE_SENTINEL'));
 assert.equal(actions,1);assert.equal(requests,4);
} finally {
 server.closeAllConnections();
 await new Promise(resolve=>server.close(resolve));
}
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT,
                   check=True, timeout=15)


def test_local_ledger_requires_backend_drain_and_excludes_synthetic_native_proofs(tmp_path):
    from benchmarks.michael.replay_trial import handoff
    bundle = handoff.bundle(tmp_path, "test-only", synthetic=True, configuration={
        "source": {}, "localInference": {"model": "test-only"}})
    assert bundle["condition"]["hosts"]["inference"]["value"] == "local-macos"
    native = {"stopReason": "session_idle", "wholeProcessQuiescent": True, "cleanupSeconds": 1,
              "nativePrompts": 0, "localInference": {"synthetic": False, "attempts": 2,
                  "result": {"status": "completed"}, "release": {"ownedRequestsDrained": True}}}
    report = {"status": "graded", "verdict": "pass", "cleanup": {"proven": True},
              "bindings": {"source_sha256": "a" * 64}, "assertions": [{"passed": True}]}
    def result():
        return handoff.terminal(bundle, native, report, {"end_to_end": 10},
            owner_exited=True, source_sha="a" * 64, expected_assertions=1)["attempts"][0]
    assert result()["verdict"] == "passed"
    native["localInference"]["release"]["ownedRequestsDrained"] = False
    assert result()["verdict"] == "ungraded"
    native["localInference"]["release"]["ownedRequestsDrained"] = True
    native["localInference"]["synthetic"] = True
    assert result()["verdict"] == "ungraded"


def test_local_post_window_grader_refuses_missing_or_wrong_release_before_docker(tmp_path, monkeypatch):
    from benchmarks.michael.local_transport import local_trial
    model = "test-only"
    run = tmp_path / model
    run.mkdir()
    (tmp_path / "seal.json").write_text(json.dumps({"frozen": {"models": [model], "package": "validator",
        "localInference": {"owningSession": "owner", "requestNamespace": "namespace"}}}))
    (run / "local-outcome.json").write_text(json.dumps({"finishedAtMs": 100}))
    monkeypatch.setattr(api.grader, "grade", lambda *args, **kwargs: pytest.fail("Docker before release"))
    for receipt in ({}, {"released": True, "ownedRequestsDrained": True, "releasedAtMs": 200,
                        "owningSession": "wrong", "requestNamespace": "namespace"}):
        with pytest.raises(api.TrialError, match="matching window release"):
            local_trial.finalize(tmp_path, receipt)


@pytest.mark.parametrize("start,end", [(0, 9000), (20000, 100000)])
def test_local_closed_window_cannot_allocate_a_ledger_or_process(tmp_path, monkeypatch, start, end):
    from benchmarks.michael.local_transport import local_trial
    frozen = {"source": {},
              "localTrialSha256": api.sha(local_trial.Path(local_trial.__file__).read_bytes()),
              "localInference": {"windowStartMs": start, "windowEndMs": end}}
    (tmp_path / "seal.json").write_text(json.dumps({"frozen": frozen}))
    monkeypatch.setattr(local_trial.native, "sources", lambda: {})
    monkeypatch.setattr(local_trial.time, "time", lambda: 10)
    monkeypatch.setattr(local_trial.handoff, "Ledger", lambda *args: pytest.fail("allocated closed slot"))
    monkeypatch.setattr(local_trial.api.runner, "launch", lambda *args: pytest.fail("started closed slot"))
    with pytest.raises(api.TrialError, match="window not open"):
        local_trial.execute(tmp_path)


def test_local_stable_warning_is_conditional_but_critical_and_swap_growth_stop():
    script = """
import assert from 'node:assert/strict';
import {localWindow} from './benchmarks/michael/local_transport/local_window.mjs';
import {LOCAL_LIMITS} from './benchmarks/michael/local_transport/local_inference.mjs';
const condition={endpoint:'http://127.0.0.1:9876/v1',synthetic:true,model:'synthetic-only',
 limits:LOCAL_LIMITS,requestSeconds:2,windowStartMs:0,windowEndMs:3600000,allowWarning:true,
 residentInfrastructure:[{name:'synthetic-idle-vm',idleVerified:true}],
 concurrency:1,grading:'after-window-release'};
let swap=100,state='warning',requests=0;
const events=[];
const make=()=>localWindow({condition,record:r=>events.push(r),clock:()=>1000,
 snapshot:()=>({memoryPressureFreePercent:53,memoryPressureState:state,
  swapUsedBytes:swap,loadAverage:[1,1,1],heavyProcesses:[]}),
 fetcher:async(url,options)=>{
  if(url.endsWith('/health'))return new Response(JSON.stringify({ok:true,active_requests:0}));
  if(url.endsWith('/models'))return new Response(JSON.stringify({data:[{id:'synthetic-only'}]}));
  requests++;swap+=10;
  return new Response(JSON.stringify({id:options.headers['x-mtplx-request-id'],model:'synthetic-only',
   usage:{prompt_tokens:2,completion_tokens:1,total_tokens:3},
   choices:[{message:{role:'assistant',content:'done'},finish_reason:'stop'}]}));
 }});
const options={prompt:'synthetic',tools:[],signal:new AbortController().signal,execute:async()=>{}};
let window=make();
assert.equal((await window.run(options)).status,'completed');
assert.equal((await window.run(options)).status,'completed');
// A second consecutive boundary increase is sustained, unlike a single sample.
swap+=10;
await assert.rejects(()=>window.run(options),/resource_pressure/);
assert(events.some(e=>e.resources?.memoryPressureState==='warning'));
assert(events.filter(e=>e.resources?.memoryPressureState==='warning')
 .every(e=>e.resources.condition==='contended/non-isolated'));
assert(events.some(e=>e.resources?.swapUsedChangeBytes===10));
await window.release();
state='critical';window=make();
const before=requests;
await assert.rejects(()=>window.run(options),/resource_pressure/);
assert.equal(requests,before);await window.release();
state='normal';window=make();
assert.equal((await window.run(options)).status,'completed');
const resources=events.findLast(e=>e.type==='local_boundary').resources;
assert.match(resources.condition,/resident-idle.*not fully isolated/);
assert.deepEqual(resources.residentInfrastructure,condition.residentInfrastructure);
await window.release();
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT,
                   check=True, timeout=10)


def test_scratch_removed_by_task_is_empty_not_fatal_but_aliases_still_cut_off(tmp_path):
    from benchmarks.michael.local_transport.scratch_scan import scan
    scratch = tmp_path / ".scratch"
    scratch.mkdir()
    identity = [scratch.stat().st_dev, scratch.stat().st_ino]
    scratch.rmdir()
    assert scan(str(scratch), identity, 10, 10) == {"bytes": 0, "entries": 0, "removed": True}
    (tmp_path / "elsewhere").mkdir()
    scratch.symlink_to(tmp_path / "elsewhere")
    with pytest.raises(OSError):
        scan(str(scratch), identity, 10, 10)
    scratch.unlink()
    script = f"""
import assert from 'node:assert/strict';
import {{discardScratch}} from './benchmarks/michael/local_transport/scratch.mjs';
assert.deepEqual(discardScratch('{scratch}',[0,0]),{{discarded:true}});
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT, check=True, timeout=10)


def test_scratch_recreated_by_task_is_a_fresh_bounded_scratch_and_discarded(tmp_path):
    from benchmarks.michael.local_transport.scratch_scan import scan
    scratch = tmp_path / ".scratch"
    scratch.mkdir()
    identity = [scratch.stat().st_dev, scratch.stat().st_ino]
    scratch.rmdir()
    (tmp_path / "placeholder").mkdir()  # keep the old inode from being reused immediately
    scratch.mkdir()
    (scratch / "a.txt").write_bytes(b"xyz")
    assert scan(str(scratch), identity, 10, 10) == {"bytes": 3, "entries": 1, "recreated": True}
    (scratch / "b.txt").write_bytes(b"x" * 20)
    with pytest.raises(ValueError, match="scratch_byte_budget"):
        scan(str(scratch), identity, 10, 10)
    with pytest.raises(ValueError, match="scratch_identity_changed"):
        scan(str(scratch), [identity[0] + 1, identity[1]], 100, 10)
    script = f"""
import assert from 'node:assert/strict';
import {{discardScratch}} from './benchmarks/michael/local_transport/scratch.mjs';
assert.deepEqual(discardScratch('{scratch}',{json.dumps(identity)}),{{discarded:true}});
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT, check=True, timeout=10)
    assert not scratch.exists()


def test_v14_tool_text_parity_sampling_and_dual_reported_recovery():
    script = """
import assert from 'node:assert/strict';
import {localLoop,LOCAL_LIMITS,recoverToolCalls,toolText} from './benchmarks/michael/local_transport/local_inference.mjs';
assert.equal(toolText({resultType:'success',textResultForLlm:'{"stdoutText":"a\\\\nb"}',toolTelemetry:{x:1}}),'{"stdoutText":"a\\\\nb"}');
assert.deepEqual(recoverToolCalls('<tool_call>{"name":"mb_action","arguments":{"op":"read","path":"TASK.md"}}</tool_call>'),[{op:'read',path:'TASK.md'}]);
assert.deepEqual(recoverToolCalls('{"name":"mb_action","arguments":"{\\\\"op\\\\":\\\\"read\\\\",\\\\"path\\\\":\\\\"a\\\\"}"}'),[{op:'read',path:'a'}]);
assert.deepEqual(recoverToolCalls('Done. I used mb_action earlier.'),[]);
assert.deepEqual(recoverToolCalls('<tool_call>{"name":"other","arguments":{}}</tool_call>'),[]);
const base={endpoint:'http://127.0.0.1:9876/v1',synthetic:true,model:'synthetic-only',limits:LOCAL_LIMITS,
 requestSeconds:2,windowStartMs:0,windowEndMs:3600000,concurrency:1,grading:'after-window-release',
 sampling:{temperature:0.6,top_p:0.95,seed:7,reasoning_effort:'medium',enable_thinking:true,bogus:'x'}};
const run=async condition=>{
 let turn=0;const bodies=[],events=[],executed=[];let strict=0;
 const result=await localLoop({condition,prompt:'p',tools:[],signal:new AbortController().signal,
  boundary:async()=>{},record:e=>events.push(e),clock:()=>1000,onStrictStop:async()=>{strict++},
  execute:async(id,args)=>{executed.push(args.path);return {resultType:'success',textResultForLlm:'TEXT-'+args.path,toolTelemetry:{}}},
  fetcher:async(url,options)=>{turn++;const body=JSON.parse(options.body);bodies.push(body);
   const message=turn===1?{role:'assistant',content:'<tool_call>{"name":"mb_action","arguments":{"op":"read","path":"A"}}</tool_call>'}:
    {role:'assistant',content:'all done'};
   return new Response(JSON.stringify({id:options.headers['x-mtplx-request-id'],model:'synthetic-only',
    usage:{prompt_tokens:10,completion_tokens:1,total_tokens:11},choices:[{message,finish_reason:'stop'}]}));}});
 return {result,bodies,events,executed,strict};
};
const strict=await run(base);
assert.equal(strict.result.status,'completed'); assert.equal(strict.bodies.length,1); assert.deepEqual(strict.executed,[]);
assert.equal(strict.bodies[0].temperature,0.6); assert.equal(strict.bodies[0].top_p,0.95); assert(!('seed' in strict.bodies[0]) && !('bogus' in strict.bodies[0]));
assert.equal(strict.bodies[0].reasoning_effort,'medium'); assert.equal(strict.bodies[0].enable_thinking,true);
assert(strict.events.some(e=>e.type==='local_final_reply'&&e.toolMarkup&&e.recoveredCalls===0));
const recovered=await run({...base,toolCallRecovery:true});
assert.equal(recovered.strict,1); assert.deepEqual(recovered.executed,['A']);
assert.equal(recovered.result.toolCallRecovered,true);
assert.equal(recovered.bodies[1].messages.at(-1).content,'TEXT-A');
assert(recovered.events.some(e=>e.type==='local_strict_stop'));
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT, check=True, timeout=20)


def test_request_metadata_is_allowlisted_to_native_tool_prompt_mode():
    script = """
import assert from 'node:assert/strict';
import {localLoop,LOCAL_LIMITS} from './benchmarks/michael/local_transport/local_inference.mjs';
const base={endpoint:'http://127.0.0.1:9876/v1',synthetic:true,model:'synthetic-only',
 limits:LOCAL_LIMITS,requestSeconds:2,windowStartMs:0,windowEndMs:3600000,
 concurrency:1,grading:'after-window-release'};
const bodies=[];
const run=condition=>localLoop({condition,prompt:'p',tools:[],signal:new AbortController().signal,
 boundary:async()=>{},record:()=>{},clock:()=>1000,execute:async()=>({}),
 fetcher:async(url,options)=>{bodies.push(JSON.parse(options.body));
  return new Response(JSON.stringify({id:options.headers['x-mtplx-request-id'],model:'synthetic-only',
   usage:{prompt_tokens:5,completion_tokens:1,total_tokens:6},
   choices:[{message:{role:'assistant',content:'done'},finish_reason:'stop'}]}));}});
await run({...base,requestMetadata:{tool_prompt_mode:'native'}});
assert.deepEqual(bodies[0].metadata,{tool_prompt_mode:'native'});
await run({...base,requestMetadata:{tool_prompt_mode:'hybrid',other:'x'}});
assert.equal(bodies[1].metadata,undefined);
await run(base);
assert.equal(bodies[2].metadata,undefined);
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT,
                   check=True, timeout=10)


def test_admission_cutoff_refuses_every_later_request_including_followups():
    script = """
import assert from 'node:assert/strict';
import {localLoop,LOCAL_LIMITS,validateLocalCondition} from './benchmarks/michael/local_transport/local_inference.mjs';
const base={endpoint:'http://127.0.0.1:9876/v1',synthetic:true,model:'synthetic-only',limits:LOCAL_LIMITS,
 requestSeconds:600,windowStartMs:0,windowEndMs:3600000,concurrency:1,grading:'after-window-release'};
assert.throws(()=>validateLocalCondition({...base,admissionCutoffMs:3600000-614000}),/local_condition_denied/);
validateLocalCondition({...base,admissionCutoffMs:3600000-615000});
let now=1000;const sent=[];
const condition={...base,admissionCutoffMs:5000};
await assert.rejects(()=>localLoop({condition,prompt:'p',tools:[],signal:new AbortController().signal,
 boundary:async()=>{},record:()=>{},clock:()=>now,execute:async()=>{now=6000;return {};},
 fetcher:async(url,options)=>{sent.push(now);const deadlineOk=true;
  return new Response(JSON.stringify({id:options.headers['x-mtplx-request-id'],model:'synthetic-only',
   usage:{prompt_tokens:5,completion_tokens:1,total_tokens:6},choices:[{message:{role:'assistant',content:null,
   tool_calls:[{id:'c',type:'function',function:{name:'mb_action',arguments:'{}'}}]},finish_reason:'tool_calls'}]}));}}),
 /local_admission_cutoff/);
assert.deepEqual(sent,[1000]);
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT,
                   check=True, timeout=10)


def test_split_tool_shape_maps_three_tools_onto_the_same_broker_action():
    script = """
import assert from 'node:assert/strict';
import {localLoop,LOCAL_LIMITS,splitTools} from './benchmarks/michael/local_transport/local_inference.mjs';
const mb={type:'function',function:{name:'mb_action',description:'Confined action.',parameters:{type:'object',
 additionalProperties:false,properties:{op:{enum:['read','write','run']},path:{type:'string'},data:{type:'string'},
 offset:{type:'integer'}},required:['op','path']}}};
const split=splitTools([mb]);
assert.deepEqual(split.map(t=>t.function.name),['read_file','write_file','run_file']);
assert.ok(split.every(t=>!('op' in t.function.parameters.properties)));
assert.deepEqual(split[1].function.parameters.required,['path','data']);
const condition={endpoint:'http://127.0.0.1:9876/v1',synthetic:true,model:'synthetic-only',limits:LOCAL_LIMITS,
 requestSeconds:2,windowStartMs:0,windowEndMs:3600000,concurrency:1,grading:'after-window-release',toolShape:'split-v1'};
const executed=[],bodies=[];let turn=0;
const calls=[['read_file',{path:'TASK.md',offset:10}],['write_file',{path:'a.py',data:'x'}],['run_file',{path:'a.py'}]];
const result=await localLoop({condition,prompt:'p',tools:[mb],signal:new AbortController().signal,boundary:async()=>{},
 record:()=>{},clock:()=>1000,execute:async(id,args)=>{executed.push(args);return {ok:true};},
 fetcher:async(url,options)=>{bodies.push(JSON.parse(options.body));const c=calls[turn++];
  const message=c?{role:'assistant',content:null,tool_calls:[{id:'c'+turn,type:'function',
   function:{name:c[0],arguments:JSON.stringify(c[1])}}]}:{role:'assistant',content:'done'};
  return new Response(JSON.stringify({id:options.headers['x-mtplx-request-id'],model:'synthetic-only',
   usage:{prompt_tokens:5,completion_tokens:1,total_tokens:6},choices:[{message,finish_reason:c?'tool_calls':'stop'}]}));}});
assert.equal(result.status,'completed');
assert.deepEqual(executed,[{op:'read',path:'TASK.md',offset:10},{op:'write',path:'a.py',data:'x'},{op:'run',path:'a.py'}]);
assert.deepEqual(bodies[0].tools.map(t=>t.function.name),['read_file','write_file','run_file']);
for (const bad of [['mb_action',{op:'read',path:'x'}],['read_file',{op:'write',path:'x'}]]) {
 await assert.rejects(()=>localLoop({condition,prompt:'p',tools:[mb],signal:new AbortController().signal,
  boundary:async()=>{},record:()=>{},clock:()=>1000,execute:async()=>({}),
  fetcher:async(url,options)=>new Response(JSON.stringify({id:options.headers['x-mtplx-request-id'],model:'synthetic-only',
   usage:{prompt_tokens:5,completion_tokens:1,total_tokens:6},choices:[{message:{role:'assistant',content:null,
   tool_calls:[{id:'b',type:'function',function:{name:bad[0],arguments:JSON.stringify(bad[1])}}]},finish_reason:'tool_calls'}]}))}),
  /local_tool_contract_denied/);
}
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT,
                   check=True, timeout=10)


def test_local_fetch_has_no_implicit_timeout_and_honours_the_deadline_signal():
    script = """
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {localFetch} from './benchmarks/michael/local_transport/local_inference.mjs';
const server=createServer((req,res)=>{let body='';req.on('data',c=>body+=c);req.on('end',()=>{
 const delay=req.url==='/slow'?1500:0;setTimeout(()=>{res.writeHead(200,{'content-type':'application/json'});
 res.end(JSON.stringify({echo:JSON.parse(body||'{}')}));},delay);});});
await new Promise(r=>server.listen(0,'127.0.0.1',r));const port=server.address().port;
const read=async r=>{const parts=[];for await (const p of r.body) parts.push(p);return JSON.parse(Buffer.concat(parts).toString());};
const ok=await localFetch(`http://127.0.0.1:${port}/v1/chat/completions`,{method:'POST',headers:{'content-type':'application/json'},
 body:JSON.stringify({a:1}),signal:AbortSignal.timeout(5000)});
assert.equal(ok.ok,true);assert.deepEqual((await read(ok)).echo,{a:1});
const slow=await localFetch(`http://127.0.0.1:${port}/slow`,{method:'POST',body:'{}',signal:AbortSignal.timeout(5000)});
assert.equal(slow.status,200);
await assert.rejects(()=>localFetch(`http://127.0.0.1:${port}/slow`,{method:'POST',body:'{}',signal:AbortSignal.timeout(200)}),
 e=>e.name==='TimeoutError');
await assert.rejects(()=>localFetch('http://localhost:1/x',{}),/local_endpoint_denied/);
server.close();
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT,
                   check=True, timeout=20)


POSTCOMMIT_PARITY_CASES = json.loads('[[{"stored": true, "mode": "generation_final_exact", "reason": "token_identical", "prefix_len": 5844, "nbytes": 123, "elapsed_s": 0.04, "error": null, "cache_hit": false, "mlx_cache_cleanup": {"cleared": true, "elapsed_s": 0.0, "reason": null, "error": ""}}, true, {"snapshot_state": "PRESENT", "stored": true, "cache_hit": false, "ssd_cache_hit": "UNKNOWN", "prefix_len": 5844, "nbytes": 123, "history_suffix_tokens": "UNKNOWN", "cached_tokens": "UNKNOWN", "suffix_tokens": "UNKNOWN", "ssd_cached_tokens": "UNKNOWN", "ssd_suffix_tokens": "UNKNOWN", "elapsed_s": 0.04, "ssd_restore_s": "UNKNOWN", "mode": "generation_final_exact", "reason": "token_identical", "error_present": null, "mlx_cache_cleanup": {"cleared": true, "elapsed_s": 0.0, "reason": null, "error_present": false}}], [{"stored": false, "mode": "async_error", "reason": "async_postcommit_raised:ValueError boom", "error": "secret text", "prefix_len": -1, "nbytes": "x", "elapsed_s": -2, "session_id": "abc", "mlx_cache_cleanup": null}, true, {"snapshot_state": "PRESENT", "stored": false, "cache_hit": "UNKNOWN", "ssd_cache_hit": "UNKNOWN", "prefix_len": "UNKNOWN", "nbytes": "UNKNOWN", "history_suffix_tokens": "UNKNOWN", "cached_tokens": "UNKNOWN", "suffix_tokens": "UNKNOWN", "ssd_cached_tokens": "UNKNOWN", "ssd_suffix_tokens": "UNKNOWN", "elapsed_s": "UNKNOWN", "ssd_restore_s": "UNKNOWN", "mode": "async_error", "reason": "async_postcommit_raised", "error_present": true, "mlx_cache_cleanup": null}], [{"mode": "weird", "reason": "memory_pressure_critical", "stored": 0, "cache_hit": null, "mlx_cache_cleanup": {"reason": "other"}}, true, {"snapshot_state": "PRESENT", "stored": "UNKNOWN", "cache_hit": null, "ssd_cache_hit": "UNKNOWN", "prefix_len": "UNKNOWN", "nbytes": "UNKNOWN", "history_suffix_tokens": "UNKNOWN", "cached_tokens": "UNKNOWN", "suffix_tokens": "UNKNOWN", "ssd_cached_tokens": "UNKNOWN", "ssd_suffix_tokens": "UNKNOWN", "elapsed_s": "UNKNOWN", "ssd_restore_s": "UNKNOWN", "mode": "UNKNOWN", "reason": "memory_pressure_critical", "error_present": "UNKNOWN", "mlx_cache_cleanup": {"cleared": "UNKNOWN", "elapsed_s": "UNKNOWN", "reason": "UNKNOWN", "error_present": "UNKNOWN"}}], [null, true, {"snapshot_state": "NULL", "stored": "UNKNOWN", "cache_hit": "UNKNOWN", "ssd_cache_hit": "UNKNOWN", "prefix_len": "UNKNOWN", "nbytes": "UNKNOWN", "history_suffix_tokens": "UNKNOWN", "cached_tokens": "UNKNOWN", "suffix_tokens": "UNKNOWN", "ssd_cached_tokens": "UNKNOWN", "ssd_suffix_tokens": "UNKNOWN", "elapsed_s": "UNKNOWN", "ssd_restore_s": "UNKNOWN", "mode": "UNKNOWN", "reason": "UNKNOWN", "error_present": "UNKNOWN", "mlx_cache_cleanup": "UNKNOWN"}], [null, false, {"snapshot_state": "ABSENT", "stored": "UNKNOWN", "cache_hit": "UNKNOWN", "ssd_cache_hit": "UNKNOWN", "prefix_len": "UNKNOWN", "nbytes": "UNKNOWN", "history_suffix_tokens": "UNKNOWN", "cached_tokens": "UNKNOWN", "suffix_tokens": "UNKNOWN", "ssd_cached_tokens": "UNKNOWN", "ssd_suffix_tokens": "UNKNOWN", "elapsed_s": "UNKNOWN", "ssd_restore_s": "UNKNOWN", "mode": "UNKNOWN", "reason": "UNKNOWN", "error_present": "UNKNOWN", "mlx_cache_cleanup": "UNKNOWN"}], ["str", true, {"snapshot_state": "INVALID", "stored": "UNKNOWN", "cache_hit": "UNKNOWN", "ssd_cache_hit": "UNKNOWN", "prefix_len": "UNKNOWN", "nbytes": "UNKNOWN", "history_suffix_tokens": "UNKNOWN", "cached_tokens": "UNKNOWN", "suffix_tokens": "UNKNOWN", "ssd_cached_tokens": "UNKNOWN", "ssd_suffix_tokens": "UNKNOWN", "elapsed_s": "UNKNOWN", "ssd_restore_s": "UNKNOWN", "mode": "UNKNOWN", "reason": "UNKNOWN", "error_present": "UNKNOWN", "mlx_cache_cleanup": "UNKNOWN"}], [{}, true, {"snapshot_state": "PRESENT", "stored": "UNKNOWN", "cache_hit": "UNKNOWN", "ssd_cache_hit": "UNKNOWN", "prefix_len": "UNKNOWN", "nbytes": "UNKNOWN", "history_suffix_tokens": "UNKNOWN", "cached_tokens": "UNKNOWN", "suffix_tokens": "UNKNOWN", "ssd_cached_tokens": "UNKNOWN", "ssd_suffix_tokens": "UNKNOWN", "elapsed_s": "UNKNOWN", "ssd_restore_s": "UNKNOWN", "mode": "UNKNOWN", "reason": "UNKNOWN", "error_present": "UNKNOWN", "mlx_cache_cleanup": "UNKNOWN"}]]')


def test_postcommit_snapshot_projection_matches_prep_reviewed_python_projection():
    script = f"""
import assert from 'node:assert/strict';
import {{projectPostcommitSnapshot}} from './benchmarks/michael/local_transport/local_inference.mjs';
for (const [raw, present, expected] of {json.dumps(POSTCOMMIT_PARITY_CASES)})
  assert.deepEqual(projectPostcommitSnapshot(raw, present), expected);
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT, check=True, timeout=10)


def test_postcommit_projection_wire_json_boundaries_are_disclosed_divergences():
    # Disclosed difference from the Python projection: JSON integral floats (3.0, 3e0) parse to the JS number 3 and
    # are accepted as counts (Python: UNKNOWN). Counts above Number.MAX_SAFE_INTEGER are UNKNOWN in JS (never a
    # rounded value), whereas Python keeps arbitrary-precision integers.
    script = """
import assert from 'node:assert/strict';
import {projectPostcommitSnapshot} from './benchmarks/michael/local_transport/local_inference.mjs';
const wire = JSON.parse('{"prefix_len":3.0,"nbytes":3e0,"cached_tokens":9007199254740993,"suffix_tokens":9007199254740991}');
const out = projectPostcommitSnapshot(wire, true);
assert.equal(out.prefix_len, 3);
assert.equal(out.nbytes, 3);
assert.equal(out.cached_tokens, 'UNKNOWN');
assert.equal(out.suffix_tokens, 9007199254740991);
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT, check=True, timeout=10)


def test_http_200_postcommit_resource_or_failure_stops_admissions_but_valid_skip_does_not():
    script = """
import assert from 'node:assert/strict';
import {localLoop,LOCAL_LIMITS} from './benchmarks/michael/local_transport/local_inference.mjs';
const condition={endpoint:'http://127.0.0.1:9876/v1',synthetic:true,model:'synthetic-only',limits:LOCAL_LIMITS,
 requestSeconds:2,windowStartMs:0,windowEndMs:3600000,concurrency:1,grading:'after-window-release'};
const run=async snapshot=>{let sent=0;const records=[];
 const result=await localLoop({condition,prompt:'p',tools:[],signal:new AbortController().signal,boundary:async()=>{},
  record:r=>records.push(r),clock:()=>1000,execute:async()=>({}),
  fetcher:async(url,options)=>{sent++;const first=sent===1;
   return new Response(JSON.stringify({id:options.headers['x-mtplx-request-id'],model:'synthetic-only',
    usage:{prompt_tokens:5,completion_tokens:1,total_tokens:6},
    mtplx_stats:snapshot===undefined?{}:{session_postcommit_snapshot:snapshot},
    choices:[{message:first?{role:'assistant',content:null,tool_calls:[{id:'c',type:'function',
     function:{name:'mb_action',arguments:'{}'}}]}:{role:'assistant',content:'done'},finish_reason:first?'tool_calls':'stop'}]}));}})
  .then(r=>r,e=>({error:e.message}));
 return {result,sent,usage:records.filter(r=>r.type==='local_request_finished').length};};
// Durable usage is retained (one finished record with usage) and no next request is sent.
let r=await run({stored:false,mode:'aborted',reason:'memory_pressure_critical'});
assert.equal(r.result.error,'local_postcommit_memory_pressure_resource_fault');assert.equal(r.sent,1);assert.equal(r.usage,1);
r=await run({stored:false,mode:'async_error',reason:'async_postcommit_raised:Boom',error:'x'});
assert.equal(r.result.error,'local_postcommit_harness_fault');assert.equal(r.sent,1);assert.equal(r.usage,1);
r=await run({stored:false,mode:'skipped',reason:'session_commit_error:IOError'});
assert.equal(r.result.error,'local_postcommit_harness_fault');assert.equal(r.sent,1);
r=await run({stored:false,mode:'skipped',reason:'sessionbank_snapshot_skipped',prefix_len:0,error:null});
assert.equal(r.result.status,'completed');assert.equal(r.sent,2);
r=await run(undefined);
assert.equal(r.result.status,'completed');
const required={...condition,postcommitRequired:true};
const runReq=async snapshot=>{let sent=0;
 const result=await localLoop({condition:required,prompt:'p',tools:[],signal:new AbortController().signal,boundary:async()=>{},
  record:()=>{},clock:()=>1000,execute:async()=>({}),
  fetcher:async(url,options)=>{sent++;return new Response(JSON.stringify({id:options.headers['x-mtplx-request-id'],model:'synthetic-only',
   usage:{prompt_tokens:5,completion_tokens:1,total_tokens:6},mtplx_stats:snapshot===undefined?{}:{session_postcommit_snapshot:snapshot},
   choices:[{message:{role:'assistant',content:'done'},finish_reason:'stop'}]}));}}).then(r=>r,e=>({error:e.message}));
 return {result,sent};};
// Stock async (not required): async_pending is an ordinary response and continues.
r=await run({stored:false,mode:'async_pending',reason:null});
assert.equal(r.result.status,'completed');assert.equal(r.sent,2);
assert.equal((await runReq({stored:false,mode:'async_pending',reason:null})).result.error,'local_postcommit_unresolved_completion_fault');
assert.equal((await runReq({stored:false,mode:'aborted',reason:null})).result.error,'local_postcommit_unresolved_completion_fault');
assert.equal((await runReq({stored:false,mode:'abandoned_stale',reason:'stale_session_revision'})).result.error,'local_postcommit_unresolved_completion_fault');
assert.equal((await runReq({stored:false,mode:'abandoned_foreground_busy',reason:'foreground_preempted_postcommit'})).result.error,'local_postcommit_unresolved_completion_fault');
assert.equal((await runReq({mode:'skipped',reason:'no_session_id'})).result.error,'local_postcommit_unknown_completion_fault');
// Positively documented skip with no mode at all continues.
assert.equal((await runReq({stored:false,reason:'no_session_id'})).result.status,'completed');
assert.equal((await runReq({stored:false,mode:'retokenized_history',reason:'estimated_oversized_snapshot'})).result.status,'completed');
// stored true with no mode, or nested cleanup error, are not successes.
assert.equal((await runReq({stored:true})).result.error,'local_postcommit_unknown_completion_fault');
assert.equal((await runReq({stored:true,mode:'generation_final_exact',mlx_cache_cleanup:{cleared:false,error:'x'}})).result.error,'local_postcommit_harness_fault');
assert.equal((await runReq({stored:false,mode:'skipped',reason:'something_new'})).result.error,'local_postcommit_unknown_completion_fault');
assert.equal((await runReq(undefined)).result.error,'local_postcommit_unknown_completion_fault');
assert.equal((await runReq({stored:true,reason:'token_identical'})).result.error,'local_postcommit_unknown_completion_fault');
assert.equal((await runReq({stored:false,mode:'skipped',reason:'no_session_id'})).result.error,'local_postcommit_unknown_completion_fault');
assert.equal((await runReq({stored:true,mode:'generation_final_exact',reason:'token_identical'})).result.status,'completed');
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT, check=True, timeout=10)


def test_controller_treats_postcommit_faults_as_window_level_stops():
    import importlib.util, sys
    path = "/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files/controllers/local_window_controller.py"
    if not __import__("os").path.exists(path):
        pytest.skip("executor controller not present in this checkout")
    sys.path.insert(0, str(api.packages.ROOT))
    spec = importlib.util.spec_from_file_location("executor_controller", path)
    controller = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(controller)
    ok = {"quiescent": True, "backendDrained": True}
    for reason in ("memory_pressure_resource_fault", "harness_fault", "unresolved_completion_fault",
                   "unknown_completion_fault"):
        assert controller.window_stop(ok, {"stopReason": f"runtime:local_postcommit_{reason}"}, {"events": []}, {})
    assert not controller.window_stop(ok, {"stopReason": "session_idle"}, {"events": []}, {})

POSTCOMMIT_TABLE = [
    # (snapshot or None for absent, required, expected fault or None)
    ({"reason": "memory_pressure_critical"}, True, "local_postcommit_memory_pressure_resource_fault"),
    ({"reason": "memory_pressure_critical"}, False, "local_postcommit_memory_pressure_resource_fault"),
    ({"mode": "async_error", "stored": False}, False, "local_postcommit_harness_fault"),
    ({"reason": "session_commit_error:IOError", "stored": False}, True, "local_postcommit_harness_fault"),
    ({"stored": True, "mode": "generation_final_exact", "error": "boom"}, True, "local_postcommit_harness_fault"),
    ({"stored": True, "mode": "generation_final_exact", "mlx_cache_cleanup": {"error": "x"}}, True, "local_postcommit_harness_fault"),
    ({"stored": False, "mode": "async_pending"}, False, None),
    ({"stored": False, "mode": "async_pending"}, True, "local_postcommit_unresolved_completion_fault"),
    ({"stored": False, "mode": "aborted"}, True, "local_postcommit_unresolved_completion_fault"),
    ({"stored": False, "mode": "abandoned_stale"}, True, "local_postcommit_unresolved_completion_fault"),
    ({"stored": False, "mode": "abandoned_foreground_busy"}, True, "local_postcommit_unresolved_completion_fault"),
    ({"stored": False, "mode": "unsafe"}, True, "local_postcommit_unresolved_completion_fault"),
    ({"stored": False, "reason": "no_session_id"}, True, None),
    ({"stored": False, "reason": "empty_boundary_prefix"}, True, None),
    ({"stored": False, "reason": "vision_keying_failed"}, True, None),
    ({"stored": False, "reason": "vision_session_cache_disabled"}, True, None),
    ({"stored": False, "reason": "no_session_id", "mode": "garbage"}, True, "local_postcommit_unknown_completion_fault"),
    ({"stored": False, "reason": "no_session_id", "mode": None}, True, "local_postcommit_unknown_completion_fault"),
    ({"stored": False, "reason": "no_session_id", "mode": 0}, True, "local_postcommit_unknown_completion_fault"),
    ({"stored": False, "reason": "no_session_id", "error": None}, True, "local_postcommit_unknown_completion_fault"),
    ({"stored": False, "mode": "retokenized_history", "reason": "sessionbank_snapshot_skipped"}, True, None),
    ({"stored": False, "mode": "retokenized_history", "reason": "estimated_oversized_snapshot"}, True, None),
    ({"stored": False, "mode": "skipped", "reason": "sessionbank_snapshot_skipped"}, True, "local_postcommit_unknown_completion_fault"),
    ({"stored": False, "mode": "disabled", "reason": "tool_rewrite_postcommit_disabled"}, True, None),
    ({"stored": False, "mode": "skipped", "reason": "gemma4_retokenized_postcommit_unsupported"}, True, None),
    ({"stored": False, "reason": "vision_session_frontier_skip"}, True, "local_postcommit_unknown_completion_fault"),
    ({"stored": False, "reason": "something_undocumented"}, True, "local_postcommit_unknown_completion_fault"),
    ({"stored": False, "mode": "generation_final_exact", "reason": "no_session_id"}, True, "local_postcommit_unknown_completion_fault"),
    ({"stored": False, "mode": "generation_prompt_boundary"}, True, "local_postcommit_unknown_completion_fault"),
    ({"stored": True, "mode": "skipped"}, True, "local_postcommit_unknown_completion_fault"),
    ({"stored": True, "mode": "generation_final_exact", "reason": "no_session_id"}, True, "local_postcommit_unknown_completion_fault"),
    ({"stored": True, "mode": "retokenized_history"}, True, None),
    ({"stored": True, "mode": "generation_final_prefix", "reason": "generation_boundary_prefix_of_history"}, True, None),
    ({"stored": True}, True, "local_postcommit_unknown_completion_fault"),
    ({"stored": None, "mode": "generation_final_exact"}, True, "local_postcommit_unknown_completion_fault"),
    ({"mode": "generation_final_exact"}, True, "local_postcommit_unknown_completion_fault"),
    (None, True, "local_postcommit_unknown_completion_fault"),
    (None, False, None),
]


def test_postcommit_required_completion_table():
    script = f"""
import assert from 'node:assert/strict';
import {{projectPostcommitSnapshot,postcommitFault}} from './benchmarks/michael/local_transport/local_inference.mjs';
for (const [raw, required, expected] of {json.dumps(POSTCOMMIT_TABLE)}) {{
  const got = postcommitFault(raw === null ? projectPostcommitSnapshot(undefined, false) : projectPostcommitSnapshot(raw, true), required, raw === null ? undefined : raw);
  assert.equal(got, expected, JSON.stringify([raw, required]));
}}
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT, check=True, timeout=10)


@pytest.mark.parametrize("snapshot,stop,tasks,http", [
    ({"stored": False, "mode": "aborted", "reason": "memory_pressure_critical"},
     "runtime:local_postcommit_memory_pressure_resource_fault", ["first"], 1),
    # private V2 surfaces a nested session_commit exception only as public error:true
    ({"stored": True, "mode": "retokenized_history", "error": True},
     "runtime:local_postcommit_harness_fault", ["first"], 1),
    ({"stored": True, "mode": "retokenized_history"}, "session_idle", ["first", "second"], 2),
])
def test_controller_admission_loop_stops_all_tasks_on_http_200_postcommit_fault(tmp_path, snapshot, stop, tasks, http):
    import importlib.util, sys
    path = "/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files/controllers/local_window_controller.py"
    if not __import__("os").path.exists(path):
        pytest.skip("executor controller not present in this checkout")
    sys.path.insert(0, str(api.packages.ROOT))
    spec = importlib.util.spec_from_file_location("executor_controller", path)
    controller = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(controller)
    model = "synthetic-only"
    script = """
import {createServer} from 'node:http';
import {writeFileSync,mkdirSync} from 'node:fs';
import {localLoop,LOCAL_LIMITS} from './benchmarks/michael/local_transport/local_inference.mjs';
const out=process.argv[1];const snapshot=JSON.parse(process.argv[2]);let http=0;
const server=createServer((req,res)=>{http++;let b='';req.on('data',c=>b+=c);req.on('end',()=>{
 res.writeHead(200,{'content-type':'application/json'});
 res.end(JSON.stringify({id:req.headers['x-mtplx-request-id'],model:'synthetic-only',
  usage:{prompt_tokens:40842,completion_tokens:7,total_tokens:40849},
  mtplx_stats:{session_postcommit_snapshot:snapshot},
  choices:[http===1?{message:{role:'assistant',content:null,tool_calls:[{id:'c',type:'function',function:{name:'mb_action',arguments:'{}'}}]},finish_reason:'tool_calls'}
   :{message:{role:'assistant',content:'done'},finish_reason:'stop'}]}));});});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const condition={endpoint:`http://127.0.0.1:${server.address().port}/v1`,synthetic:true,model:'synthetic-only',limits:LOCAL_LIMITS,
 requestSeconds:5,windowStartMs:Date.now()-1000,windowEndMs:Date.now()+3600000,concurrency:1,grading:'after-window-release',postcommitRequired:true};
mkdirSync(out+'/receipt',{recursive:true});const events=[];let n=0;
const record=r=>{events.push(r);writeFileSync(`${out}/receipt/local-event-${++n}.json`,JSON.stringify(r));};
let stop='session_idle';
try{await localLoop({condition,prompt:'p',tools:[],signal:new AbortController().signal,boundary:async()=>{},record,execute:async()=>({})});}
catch(e){stop='runtime:'+e.message;}
server.close();
writeFileSync(out+'/receipt/terminal.json',JSON.stringify({stopReason:stop,localInference:{events,httpRequests:http}}));
"""
    schedule = [{"task": "first", "slot": "trials/first/repeat-1"}, {"task": "second", "slot": "trials/second/repeat-1"}]
    started = []

    def execute(slot):
        started.append(slot.parent.name)
        run = slot / model
        subprocess.run(["node", "--input-type=module", "-e", script, str(run), json.dumps(snapshot)], cwd=api.packages.ROOT,
                       check=True, timeout=20)
        return {"quiescent": True, "backendDrained": True, "status": "awaiting-post-window-verification"}

    condition = {"model": model, "windowEndMs": (__import__("time").time() + 3600) * 1000, "inputBound": "empirical-v15"}
    executed = controller.admit_tasks(tmp_path, condition, schedule, [], lambda label: None, execute)
    assert executed == tasks and started == tasks                  # fault: no next TASK admission
    terminal = json.loads((tmp_path / "trials/first/repeat-1" / model / "receipt/terminal.json").read_text())
    assert terminal["stopReason"] == stop
    assert terminal["localInference"]["httpRequests"] == http      # fault: no second HTTP request
    finished = [e for e in terminal["localInference"]["events"] if e["type"] == "local_request_finished"]
    assert finished[0]["usage"]["inputTokens"] == 40842 and finished[0]["usage"]["outputTokens"] == 7
    durable = json.loads((tmp_path / "trials/first/repeat-1" / model / "receipt/local-event-2.json").read_text())
    assert durable["type"] == "local_request_finished" and durable["usage"]["inputTokens"] == 40842
    assert durable["postcommitSnapshot"]["reason"] == snapshot.get("reason", "UNKNOWN")  # absent is UNKNOWN
    assert durable["postcommitSnapshot"]["stored"] is snapshot["stored"]
    assert durable["postcommitSnapshot"]["error_present"] == (True if snapshot.get("error") else "UNKNOWN")
    assert durable["postcommitSnapshot"].get("mode") == snapshot["mode"]


@pytest.mark.parametrize("mode,required,drained", [
    ("http500", True, False), ("timeout", True, False), ("invalid", True, False),
    ("forged", True, False),           # adapter receipt claims drained; durable events lack the HTTP 200
    ("http204", True, False),          # 2xx is not the literal 200 required for acknowledgement
    ("malformedpc", True, False),      # finished event exists, but PC completion metadata is malformed
    ("error200", True, True),          # literal 200 + awaited harness fault (error:true): drained, still a stop
    ("pressure200", True, True),       # literal 200 + awaited critical-pressure outcome: drained, still a stop
    ("http500", False, True),          # stock comparator: health idle remains the drain basis
])
def test_required_owned_completion_is_not_drained_by_health_idle_alone(tmp_path, monkeypatch, mode, required, drained):
    import importlib.util, sys
    path = "/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files/controllers/local_window_controller.py"
    if not __import__("os").path.exists(path):
        pytest.skip("executor controller not present in this checkout")
    sys.path.insert(0, str(api.packages.ROOT))
    spec = importlib.util.spec_from_file_location("executor_controller", path)
    controller = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(controller)
    model, ns = "synthetic-only", "mbr3-synthetic-pc"
    # The stub's health always reports active 0, standing in for queued idle post-commit work it does not count.
    script = """
import {createServer} from 'node:http';
import {writeFileSync,mkdirSync} from 'node:fs';
import {localWindow} from './benchmarks/michael/local_transport/local_window.mjs';
import {LOCAL_LIMITS} from './benchmarks/michael/local_transport/local_inference.mjs';
const [out,mode,required]=[process.argv[1],process.argv[2],process.argv[3]==='true'];let http=0;
const server=createServer((req,res)=>{const reply=(v,s=200)=>{res.writeHead(s,{'content-type':'application/json'});res.end(JSON.stringify(v))};
 if(req.url==='/health')return reply({ok:true,active_requests:0});
 if(req.url==='/v1/models')return reply({data:[{id:'synthetic-only'}]});
 http++;req.resume();req.on('end',()=>{
  if(mode==='http500'||mode==='forged')return reply({error:'x'},500);
  if(mode==='timeout')return;
  if(mode==='invalid')return res.end('not json');
  const pc={malformedpc:{stored:true,mode:'garbage'},pressure200:{stored:false,mode:'aborted',reason:'memory_pressure_critical'}}[mode]
   ??{stored:true,mode:'retokenized_history',error:true};
  reply({id:req.headers['x-mtplx-request-id'],model:'synthetic-only',usage:{prompt_tokens:9,completion_tokens:2,total_tokens:11},
   mtplx_stats:{session_postcommit_snapshot:pc},
   choices:[{message:{role:'assistant',content:'done'},finish_reason:'stop'}]},mode==='http204'?204:200);});});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const now=Date.now();
const condition={endpoint:`http://127.0.0.1:${server.address().port}/v1`,synthetic:true,model:'synthetic-only',limits:LOCAL_LIMITS,
 requestSeconds:mode==='timeout'?0.2:5,windowStartMs:now-1000,windowEndMs:now+60000,concurrency:1,grading:'after-window-release',
 requestNamespace:'mbr3-synthetic-pc',postcommitRequired:required};
const events=[];const window=localWindow({condition,record:r=>events.push(r),
 snapshot:()=>({memoryPressureFreePercent:45,memoryPressureState:'normal',loadAverage:[1,1,1],heavyProcesses:[]})});
let stop='session_idle';
try{await window.run({prompt:'p',tools:[],signal:new AbortController().signal,execute:async()=>({})});}catch(e){stop='runtime:'+e.message;}
const release=await window.release();
if(mode==='forged')release.ownedRequestsDrained=true;
server.closeAllConnections();server.close();
mkdirSync(out+'/receipt',{recursive:true});
writeFileSync(out+'/receipt/terminal.json',JSON.stringify({stopReason:stop,localInference:{events,release,httpRequests:http}}));
writeFileSync(out+'/local-outcome.json',JSON.stringify({quiescent:true,backendDrained:release.ownedRequestsDrained}));
"""
    slot = tmp_path / "trials/first/repeat-1"
    (slot / model).mkdir(parents=True)
    (slot / "ledger.jsonl").write_text("")
    subprocess.run(["node", "--input-type=module", "-e", script, str(slot / model), mode, str(required).lower()],
                   cwd=api.packages.ROOT, check=True, timeout=20)
    (tmp_path / "condition.json").write_text(json.dumps({"model": model, "requestNamespace": ns,
        "owningSession": "synthetic", "postcommitRequired": required}))
    (tmp_path / "schedule.json").write_text(json.dumps([{"task": "first", "slot": "trials/first/repeat-1"}]))
    (tmp_path / "execution-ended.json").write_text(json.dumps({"executed": ["first"]}))  # positive closure
    health_calls = []
    monkeypatch.setattr(controller, "health", lambda c: health_calls.append(1) or {"ok": True, "activeRequests": 0})
    monkeypatch.setattr(controller, "metadata", lambda: {})
    terminal = json.loads((slot / model / "receipt/terminal.json").read_text())
    assert terminal["localInference"]["httpRequests"] == 1         # no retry
    adapter = terminal["localInference"]["release"]
    assert adapter["endpointIdle"] is True
    if mode != "forged":
        assert adapter["ownedRequestsDrained"] is drained
    if drained:
        receipt = controller.release(tmp_path)
    else:
        with pytest.raises(api.TrialError, match="unproven"):
            controller.release(tmp_path)
        receipt = json.loads((tmp_path / "release.json").read_text())
        with pytest.raises(api.TrialError, match="complete global release"):
            controller.finalize(tmp_path)                           # no deferred grading
    assert health_calls == [1] and receipt["endpointIdle"] is True
    assert receipt["released"] is drained and receipt["ownedRequestsDrained"] is drained
    assert receipt["nativeRestoration"] == ("observed_idle" if drained else "blocked_unknown_owned_completion")
    supervisor = controller.supervisor_release(tmp_path)
    assert supervisor["complete_drain"] is drained
    assert (supervisor["owned_completion_unacknowledged"] == []) is drained
    by_type = lambda kind: [e for e in terminal["localInference"]["events"] if e["type"] == kind]
    if required and mode == "http204":
        assert by_type("local_request_failed")[0]["httpStatus"] == 204 and not by_type("local_request_finished")
    elif required and mode in ("malformedpc", "error200", "pressure200"):
        finished = by_type("local_request_finished")[0]
        assert finished["httpStatus"] == 200
        assert finished["postcommitAcknowledgement"] == {"malformedpc": "unknown", "error200": "awaited_harness_fault",
                                                         "pressure200": "awaited_resource_fault"}[mode]
    outcome = json.loads((slot / model / "local-outcome.json").read_text())
    stops = controller.window_stop(outcome, terminal, terminal["localInference"], {})
    assert stops is True                                            # every arm, incl. error200, is a global stop
    if not drained:
        # Unknown owned completion: no termination path exists; restoration stays with Local AI setup/user.
        assert not hasattr(controller, "accept_supervisor_termination")
        assert supervisor["native_restoration"] == "RESTORATION_BLOCKED"
        assert supervisor["termination_authorized"] is False
        assert receipt["windowStop"] == "harness_fault:owned_completion_unknown"
        assert not (tmp_path / "finalized.json").exists()
    else:
        assert receipt["windowStop"] is None and supervisor["termination_authorized"] is False


def _controller(monkeypatch):
    import importlib.util, sys
    path = "/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files/controllers/local_window_controller.py"
    if not __import__("os").path.exists(path):
        pytest.skip("executor controller not present in this checkout")
    sys.path.insert(0, str(api.packages.ROOT))
    spec = importlib.util.spec_from_file_location("executor_controller", path)
    controller = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(controller)
    monkeypatch.setattr(controller, "health", lambda c: {"ok": True, "activeRequests": 0})
    monkeypatch.setattr(controller, "metadata", lambda: {})
    monkeypatch.setattr(controller.native, "sources", lambda: {"native": "pinned"})
    return controller


def _window(root, controller, required=True):
    root.mkdir(parents=True, exist_ok=True)
    (root / "serving.json").write_text('{"serving":1}')
    (root / "lease.json").write_text('{"lease":1}')
    (root / "condition.json").write_text(json.dumps({"model": "synthetic-only", "requestNamespace": "mbr3-synthetic-pc",
        "owningSession": "synthetic", "postcommitRequired": required,
        "servingReceiptSha256": controller.digest(root / "serving.json")}))
    (root / "schedule.json").write_text(json.dumps([{"task": "first", "slot": "trials/first/repeat-1"},
                                                    {"task": "second", "slot": "trials/second/repeat-1"}]))
    (root / "controller.json").write_text(json.dumps({"sha256": controller.digest(controller.__file__),
                                                      "source": {"native": "pinned"}}))
    controller.bind_lease(root, root / "lease.json")


def test_required_release_needs_positive_admission_closure_and_zero_admissions_is_proven(tmp_path, monkeypatch):
    controller = _controller(monkeypatch)
    # No execution-ended.json and no ledger: absence is not zero admissions.
    open_root = tmp_path / "open"
    _window(open_root, controller)
    (open_root / "started.json").write_text("{}")
    with pytest.raises(api.TrialError, match="unproven"):
        controller.release(open_root)
    assert json.loads((open_root / "release.json").read_text())["nativeRestoration"] == "blocked_unknown_owned_completion"
    assert controller.supervisor_release(open_root)["complete_drain"] is False
    packet = controller.completion_packet(open_root, open_root / "serving.json", open_root / "lease.json")
    assert packet["completion"] == "unknown_admissions_open" and packet["ownedStarted"] is None
    assert packet["zeroAdmissionsProven"] is False
    # Positively closed with nothing executed and no ledger: proven zero admissions, drained.
    zero = tmp_path / "zero"
    _window(zero, controller)
    (zero / "started.json").write_text("{}")
    (zero / "execution-ended.json").write_text(json.dumps({"executed": []}))
    packet = controller.completion_packet(zero, zero / "serving.json", zero / "lease.json")
    assert packet["completion"] == "zero_admissions_proven" and packet["ownedStarted"] == 0
    assert packet["bindingProblems"] == [] and packet["phase"] == "admissions_closed"
    receipt = controller.release(zero)
    assert receipt["released"] is True and receipt["ownedCompletion"]["admissionsClosed"] is True
    assert controller.supervisor_release(zero)["complete_drain"] is True
    # A ledger that execution-ended does not list breaks closure.
    gap = tmp_path / "gap"
    _window(gap, controller)
    (gap / "started.json").write_text("{}")
    (gap / "execution-ended.json").write_text(json.dumps({"executed": []}))
    (gap / "trials/first/repeat-1").mkdir(parents=True)
    (gap / "trials/first/repeat-1/ledger.jsonl").write_text("")
    packet = controller.completion_packet(gap, gap / "serving.json", gap / "lease.json")
    assert packet["completion"] == "blocked_binding_mismatch" and "executed_ledger_mismatch" in packet["bindingProblems"]


def test_completion_packet_counts_and_binding_mismatches(tmp_path, monkeypatch):
    controller = _controller(monkeypatch)
    _window(tmp_path, controller)
    (tmp_path / "started.json").write_text("{}")
    (tmp_path / "execution-ended.json").write_text(json.dumps({"executed": ["first"]}))
    run = tmp_path / "trials/first/repeat-1/synthetic-only"
    (run / "receipt").mkdir(parents=True)
    (tmp_path / "trials/first/repeat-1/ledger.jsonl").write_text("")
    a, b = "chatcmpl-mbr3-synthetic-pc-a", "chatcmpl-mbr3-synthetic-pc-b"
    events = [{"type": "local_request_started", "requestId": a},
              {"type": "local_request_finished", "requestId": a, "httpStatus": 200,
               "postcommitAcknowledgement": "awaited_completed_or_documented_skip"},
              {"type": "local_request_started", "requestId": b},
              {"type": "local_request_failed", "requestId": b, "httpStatus": 500}]
    (run / "receipt/terminal.json").write_text(json.dumps({"localInference": {"events": events}}))
    packet = controller.completion_packet(tmp_path, tmp_path / "serving.json", tmp_path / "lease.json")
    assert (packet["ownedStarted"], packet["ownedAcknowledgedHttp200"], packet["ownedUnknown"],
            packet["ownedFailedEvents"]) == (2, 1, 1, 1)
    assert packet["unacknowledgedRequestIds"] == [b] and packet["completion"] == "unknown_owned_completion"
    assert packet["bindings"]["postcommitRequired"] is True and packet["bindingProblems"] == []
    (tmp_path / "other.json").write_text("{}")
    stale = controller.completion_packet(tmp_path, tmp_path / "other.json", tmp_path / "other.json")
    assert {"servingReceiptSha256_mismatch", "acceptedLeaseSha256_mismatch"} <= set(stale["bindingProblems"])
    assert stale["completion"] == "blocked_binding_mismatch" and stale["ownedStarted"] is None
    monkeypatch.setattr(controller.native, "sources", lambda: {"native": "changed"})
    assert "native_source_epoch_mismatch" in controller.completion_packet(
        tmp_path, tmp_path / "serving.json", tmp_path / "lease.json")["bindingProblems"]
    monkeypatch.setattr(controller.native, "sources", lambda: {"native": "pinned"})
    events[0]["requestId"] = "chatcmpl-foreign-a"
    (run / "receipt/terminal.json").write_text(json.dumps({"localInference": {"events": events}}))
    assert "request_namespace_or_identity_mismatch" in controller.completion_packet(
        tmp_path, tmp_path / "serving.json", tmp_path / "lease.json")["bindingProblems"]


def test_remote_home_strix_condition_validation():
    script = """
import assert from 'node:assert/strict';
import {validateLocalCondition,LOCAL_LIMITS,localFetch} from './benchmarks/michael/local_transport/local_inference.mjs';
const base={deployment:'home-strix',endpoint:'http://ai-01:8080/v1',remoteHost:'ai-01',quiescenceProbe:'slots',
 model:'inkling-2-mini',limits:LOCAL_LIMITS,requestSeconds:600,windowStartMs:0,windowEndMs:3600000,concurrency:1,
 grading:'after-window-release',windowApproved:true,setupAcknowledged:true,owningSession:'s',requestNamespace:'mbr3-home-x'};
validateLocalCondition(base);
validateLocalCondition({...base,endpoint:'http://ai-02.tail1234.ts.net:8000/v1',remoteHost:'ai-02'});
validateLocalCondition({...base,endpoint:'http://100.101.2.3:8080/v1',remoteHost:'100.101.2.3',quiescenceProbe:'none'});
validateLocalCondition({...base,windowEndMs:12*3600000});
assert.throws(()=>validateLocalCondition({...base,windowEndMs:12*3600000+1}),/local_condition_denied/);
const {deployment,remoteHost,quiescenceProbe,...mac}=base;
assert.throws(()=>validateLocalCondition({...mac,endpoint:'http://127.0.0.1:8000/v1',windowEndMs:3*3600000+1}),/local_condition_denied/);
for (const bad of [{endpoint:'http://example.com:8080/v1'},{endpoint:'http://10.0.0.5:8080/v1',remoteHost:'10.0.0.5'},
  {endpoint:'https://ai-01:8080/v1'},{endpoint:'http://100.200.1.1:80/v1',remoteHost:'100.200.1.1'}])
 assert.throws(()=>validateLocalCondition({...base,...bad}),/local_endpoint_denied/);
for (const bad of [{remoteHost:'ai-02'},{postcommitRequired:true},{quiescenceProbe:'metrics'},{deployment:'home-other'},
  {responseModel:''},{thinkingTransport:'kwargs-only'},{sweepStreams:17},{sweepStreams:0}])
 assert.throws(()=>validateLocalCondition({...base,...bad}),/local_condition_denied|local_endpoint_denied/);
validateLocalCondition({...base,sshIdentity:'/Users/mvh/.ssh/homelab_ed25519'});
for (const bad of ['~/.ssh/homelab_ed25519','/Users/mvh/.ssh/id_rsa','/tmp/homelab_ed25519','/Users/x/../y/.ssh/homelab_ed25519'])
 assert.throws(()=>validateLocalCondition({...base,sshIdentity:bad}),/local_condition_denied/);
const {sshIdentity}=await import('./benchmarks/michael/local_transport/local_window.mjs');
assert.equal(sshIdentity({sshIdentity:'/Users/mvh/.ssh/homelab_ed25519'}),'/Users/mvh/.ssh/homelab_ed25519');
assert.throws(()=>sshIdentity({sshIdentity:'/etc/passwd'}),/remote_ssh_identity_denied/);
validateLocalCondition({...base,deployment:'home-strix-fullctx',inputBound:'native-token-v19'});
assert.throws(()=>validateLocalCondition({...base,deployment:'home-strix-fullctx'}),/local_condition_denied/);
assert.throws(()=>validateLocalCondition({...base,inputBound:'native-token-v19'}),/local_condition_denied/);
const {deployment:_d,remoteHost:_r,quiescenceProbe:_q,...macBase}=base;
validateLocalCondition({...macBase,endpoint:'http://127.0.0.1:8000/v1',inputBound:'native-token-v19'});   // Mac native row v21
validateLocalCondition({...base,inputBound:'server-context-v20',serverContextTokens:65536,requestSeconds:2400});
for (const bad of [{inputBound:'server-context-v20'},{inputBound:'server-context-v20',serverContextTokens:16384},
  {serverContextTokens:65536},{inputBound:'server-context-v20',serverContextTokens:65536,deployment:'home-strix-fullctx'},
  {requestSeconds:2401}])
 assert.throws(()=>validateLocalCondition({...base,...bad}),/local_condition_denied/);
const {inputGuardrail}=await import('./benchmarks/michael/local_transport/local_inference.mjs');
assert.equal(inputGuardrail({inputBound:'server-context-v20',serverContextTokens:65536}),49152);
assert.equal(inputGuardrail({}),229376);
const {nativeTokenEstimate}=await import('./benchmarks/michael/local_transport/local_inference.mjs');
assert.equal(nativeTokenEstimate({inputTokens:100000,inputBytes:400000,messages:10},440000,12),121000+512);
// Without the exact validated host the loopback client refuses a remote URL.
await assert.rejects(()=>localFetch('http://ai-01:8080/v1/models'),/local_endpoint_denied/);
await assert.rejects(()=>localFetch('http://ai-01:8080/v1/models',{allowHost:'ai-02'}),/local_endpoint_denied/);
// v26 Mac-local llama.cpp: loopback only, never the MTPLX port, and only with the explicit runtime flag.
const macLocal={...base,endpoint:'http://127.0.0.1:8090/v1',remoteHost:'127.0.0.1',macLocalRuntime:'llama.cpp'};
validateLocalCondition(macLocal);
assert.throws(()=>validateLocalCondition({...macLocal,endpoint:'http://127.0.0.1:8000/v1'}),/local_endpoint_denied/);
assert.throws(()=>validateLocalCondition({...macLocal,macLocalRuntime:undefined}),/local_endpoint_denied|local_condition_denied/);
assert.throws(()=>validateLocalCondition({...base,macLocalRuntime:'llama.cpp'}),/local_condition_denied/);
// v27: a separately launched MTPLX on another loopback port is allowed; never port 8000; other runtimes denied.
validateLocalCondition({...macLocal,endpoint:'http://127.0.0.1:8092/v1',macLocalRuntime:'mtplx'});
assert.throws(()=>validateLocalCondition({...macLocal,endpoint:'http://127.0.0.1:8000/v1',macLocalRuntime:'mtplx'}),/local_endpoint_denied/);
assert.throws(()=>validateLocalCondition({...macLocal,macLocalRuntime:'vllm'}),/local_condition_denied|local_endpoint_denied/);
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT, check=True, timeout=10)


def test_remote_parser_and_energy_integration_disclose_unknowns():
    script = r"""
import assert from 'node:assert/strict';
import {parseRemoteProbe,integrateEnergy} from './benchmarks/michael/local_transport/local_window.mjs';
const full=parseRemoteProbe('MemTotal:  131072000 kB\nMemAvailable: 65536000 kB\nSwapTotal: 8388608 kB\nSwapFree: 8388608 kB\nloadavg 0.5 0.4 0.3\npower1_average 85000000\ntemp1_input 61000\nmem_info_gtt_used 60000000000\nmem_info_gtt_total 120259084288\n');
assert.equal(full.memAvailablePercent,50);assert.equal(full.swapUsedBytes,0);assert.equal(full.gpuPowerWatts,85);
assert.equal(full.gpuPowerSource,'amdgpu hwmon power1_average');assert.equal(full.gpuTempC,61);
const nopower=parseRemoteProbe('MemTotal: 100 kB\nMemAvailable: 50 kB\nSwapTotal: 0 kB\nSwapFree: 0 kB\n');
assert.equal(nopower.gpuPowerWatts,null);assert.equal(nopower.gpuPowerSource,null);   // unknown, not zero
assert.throws(()=>parseRemoteProbe('garbage'),/remote_metadata_unavailable/);
const s=[[0n,100e6],[1000000000n,100e6],[2000000000n,200e6]];
const e=integrateEnergy(s,0n,2000000000n);
assert.equal(e.energyJoules,250);assert.equal(e.samples,3);assert.equal(e.coverage,1);
assert.equal(integrateEnergy([[0n,1]],0n,1n).energyJoules,null);
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT, check=True, timeout=10)


def test_remote_real_http_stub_slots_probe_identity_meter_and_stop_on_ambiguous():
    script = """
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {localWindow} from './benchmarks/michael/local_transport/local_window.mjs';
import {LOCAL_LIMITS} from './benchmarks/michael/local_transport/local_inference.mjs';
let mode='ok',http=0,busy=false,slots='ok';
const server=createServer((req,res)=>{const reply=(v,s=200)=>{res.writeHead(s,{'content-type':'application/json'});res.end(JSON.stringify(v))};
 if(req.url==='/v1/models')return reply({data:[{id:'other'},{id:'inkling-2-mini'}]});
 if(req.url==='/slots')return slots==='bad'?reply({nope:1}):reply([{id:0,is_processing:busy}]);
 if(req.url==='/props')return slots==='bad'?reply({load:{slots:1}}):reply({load:{slots:1,slots_busy:busy?1:0,waiting:0}});
 http++;const parts=[];req.on('data',p=>parts.push(p));req.on('end',()=>{globalThis.lastBody=JSON.parse(Buffer.concat(parts));
  if(mode==='500')return reply({error:'x'},500);
  reply({id:'chatcmpl-serverchosen',model:'inkling-2-mini-iq4nl',usage:{prompt_tokens:30,completion_tokens:3,total_tokens:33,
   timings:{prefill_ms:12.5,decode_tokens_per_sec:58.4,note:'text dropped',spec:{accept_rate:0.4,ran:true,name:'x'},arr:[1]}},
   timings:{predicted_per_second:38.6,draft_n:10,draft_n_accepted:4},
   choices:[{message:{role:'assistant',content:'done',...(mode==='think'?{reasoning_content:'hmm'}:{})},finish_reason:'stop'}]});});});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const now=Date.now();
const condition={deployment:'home-strix',synthetic:true,endpoint:`http://127.0.0.1:${server.address().port}/v1`,quiescenceProbe:'slots',
 model:'inkling-2-mini',responseModel:'inkling-2-mini-iq4nl',limits:LOCAL_LIMITS,requestSeconds:5,windowStartMs:now-1000,
 windowEndMs:now+60000,concurrency:1,grading:'after-window-release',requestNamespace:'mbr3-home-test'};
const meter={start:()=>({t:1}),stop:async()=>({energyJoules:12.5,samples:4,coverage:0.9,source:'amdgpu hwmon power1_average'})};
const opts={prompt:'p',tools:[],signal:new AbortController().signal,execute:async()=>({})};
const make=(c=condition)=>{const events=[];return {events,w:localWindow({condition:c,record:e=>events.push(e),meter,
 remoteMetadata:()=>({memAvailablePercent:60,swapUsedBytes:0,gpuPowerWatts:40}),snapshot:()=>({})})};};
let {events,w}=make();
assert.equal((await w.run(opts)).status,'completed');
const fin=events.find(e=>e.type==='local_request_finished');
assert.equal(fin.requestIdEchoed,false);assert.equal(fin.serverResponseId,'chatcmpl-serverchosen');
assert.equal(fin.energyJoules,12.5);assert.equal(fin.power.source,'amdgpu hwmon power1_average');
assert.equal(events.find(e=>e.type==='local_boundary').resources.server.gpuPowerWatts,40);
let rel=await w.release();assert.equal(rel.ownedRequestsDrained,true);assert.equal(rel.drainBasis,'observed idle via slots');
assert.equal(fin.reasoningObserved,false);
assert.deepEqual(fin.runtimeTimings,{prefill_ms:12.5,decode_tokens_per_sec:58.4,'spec.accept_rate':0.4,'spec.ran':true});
assert.deepEqual(fin.responseTimings,{predicted_per_second:38.6,draft_n:10,draft_n_accepted:4});
// Thinking transport mirror: same frozen values also in chat_template_kwargs; reasoning evidence recorded.
let lastBody=null;mode='think';http=0;
({events,w}=make({...condition,sampling:{enable_thinking:true,reasoning_effort:'medium'},thinkingTransport:'top-level+chat_template_kwargs'}));
assert.equal((await w.run(opts)).status,'completed');
assert.deepEqual(globalThis.lastBody.chat_template_kwargs,{enable_thinking:true,reasoning_effort:'medium'});
assert.equal(globalThis.lastBody.enable_thinking,true);assert.equal(globalThis.lastBody.reasoning_effort,'medium');
assert.equal(events.find(e=>e.type==='local_request_finished').reasoningObserved,true);mode='ok';
// Lucebox props-load probe: idle passes, busy is contention, malformed is ambiguous.
({events,w}=make({...condition,quiescenceProbe:'props-load'}));assert.equal((await w.run(opts)).status,'completed');
busy=true;({events,w}=make({...condition,quiescenceProbe:'props-load'}));await assert.rejects(()=>w.run(opts),/local_endpoint_contention/);busy=false;
slots='bad';({events,w}=make({...condition,quiescenceProbe:'props-load'}));await assert.rejects(()=>w.run(opts),/local_health_identity_ambiguous/);slots='ok';
// Sweep of N=2: one other active slot is our sibling stream, not contention.
busy=true;http=0;({events,w}=make({...condition,sweepStreams:2}));
assert.equal((await w.run(opts)).status,'completed');busy=false;
// Busy slot at a boundary: contention stop before any request.
busy=true;http=0;({events,w}=make());
await assert.rejects(()=>w.run(opts),/local_endpoint_contention/);assert.equal(http,0);busy=false;
// Malformed /slots is ambiguous: stop.
slots='bad';({events,w}=make());await assert.rejects(()=>w.run(opts),/local_health_identity_ambiguous/);slots='ok';
// Wrong served model name: identity stop after one request, no retry.
({events,w}=make({...condition,responseModel:'something-else'}));http=0;
await assert.rejects(()=>w.run(opts),/local_response_identity_or_shape/);assert.equal(http,1);
// HTTP 500: request failed, one HTTP, no retry; meter still stopped.
mode='500';http=0;({events,w}=make());
await assert.rejects(()=>w.run(opts),/local_http_status:500/);assert.equal(http,1);
assert.equal(events.filter(e=>e.type==='local_request_failed').length,1);
// Probe 'none': server idle unobservable; drain basis is client conclusion, disclosed.
mode='ok';({events,w}=make({...condition,quiescenceProbe:'none'}));
assert.equal((await w.run(opts)).status,'completed');rel=await w.release();
const t0=Date.now();assert.equal(rel.endpointIdle,null);assert.equal(rel.ownedRequestsDrained,true);
assert.match(rel.drainBasis,/unobservable/);
({events,w}=make({...condition,quiescenceProbe:'none'}));const r0=Date.now();await w.release();
assert(Date.now()-r0<2000,'probe none must not poll the cleanup reserve');
// Remote metadata failure is a stop.
({events,w}=make());w=localWindow({condition,record:()=>{},meter,remoteMetadata:()=>{throw new Error('ssh')},snapshot:()=>({})});
await assert.rejects(()=>w.run(opts),/remote_metadata_unavailable/);
server.closeAllConnections();server.close();
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT, check=True, timeout=30)


def test_fullctx_has_no_byte_cap_and_stops_at_the_native_token_guardrail():
    script = """
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {localLoop,LOCAL_LIMITS} from './benchmarks/michael/local_transport/local_inference.mjs';
let http=0;const prompts=[];
const server=createServer((req,res)=>{http++;const parts=[];req.on('data',p=>parts.push(p));req.on('end',()=>{
 prompts.push(Buffer.concat(parts).length);
 res.writeHead(200,{'content-type':'application/json'});
 res.end(JSON.stringify({id:'x',model:'m',usage:{prompt_tokens:http===1?60000:225000,completion_tokens:5,total_tokens:http===1?60005:225005},
  choices:[{message:{role:'assistant',content:null,tool_calls:[{id:'c'+http,type:'function',function:{name:'read_file',arguments:'{"path":"a"}'}}]},finish_reason:'tool_calls'}]}));});});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const now=Date.now();
const condition={deployment:'home-strix-fullctx',inputBound:'native-token-v19',synthetic:true,quiescenceProbe:'none',
 endpoint:`http://127.0.0.1:${server.address().port}/v1`,model:'m',limits:LOCAL_LIMITS,requestSeconds:5,toolShape:'split-v1',
 windowStartMs:now-1000,windowEndMs:now+60000,concurrency:1,grading:'after-window-release',requestNamespace:'mbr3-home-fc'};
const tools=[{type:'function',function:{name:'mb_action',description:'d',parameters:{type:'object',properties:{op:{type:'string'},path:{type:'string'},data:{type:'string'},offset:{type:'integer'}},required:['op']}}}];
const events=[];
// A 250 KB prompt is admitted (no 192 KiB byte cap), then the native-count estimate stops the next request.
const big='x'.repeat(250000);
await assert.rejects(()=>localLoop({condition,prompt:big,tools,signal:new AbortController().signal,boundary:async()=>{},
 record:e=>events.push(e),execute:async()=>({resultType:'success',textResultForLlm:'y'.repeat(20000)})}),
 /local_context_budget_token_guardrail/);
assert.equal(http,2);assert(prompts[0]>196608);
assert(events.filter(e=>e.type==='local_request_started').every(e=>Number.isInteger(e.nativeTokenEstimate)));
server.close();
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT, check=True, timeout=20)


def test_persistent_sampler_parses_stream_and_meters_off_the_critical_path():
    script = r"""
import assert from 'node:assert/strict';
import {EventEmitter} from 'node:events';
import {PassThrough} from 'node:stream';
import {parseSamplerLine,streamEnergy,remoteSampler} from './benchmarks/michael/local_transport/local_window.mjs';
const s=parseSamplerLine('S 80000000 99 131072000 65536000 8388608 8388608 61000 6000',1000);
assert.equal(s.powerWatts,80);assert.equal(s.memAvailablePercent,50);assert.equal(s.swapUsedBytes,0);assert.equal(s.gpuTempC,61);
assert.equal(parseSamplerLine('S - - 100 50 0 0 - -',0).powerWatts,null);          // unknown power, not zero
assert.equal(parseSamplerLine('garbage',0),null);
const samples=[0,1000,2000,3000].map((t,i)=>({atMs:t,powerWatts:[100,100,200,200][i]}));
assert.equal(streamEnergy(samples,0,3000).energyJoules,450);
const short=streamEnergy(samples,1200,1700);                                         // sub-second request
assert.equal(short.energyJoules,72.5);assert.equal(short.samples,0);  // interpolated 120 W -> 170 W
assert.equal(streamEnergy([],0,1000).energyJoules,null);
// Fake ssh child: lines stream in; latest() and meter need no ssh call and no wait.
let t=0;const child=new EventEmitter();child.stdout=new PassThrough();child.kill=()=>{};
const sampler=remoteSampler('ai-01','/Users/x/.ssh/homelab_ed25519',{spawnImpl:()=>child,now:()=>t});
child.stdout.write('SOURCE power1_average\nS 50000000 10 100 50 0 0 40000 1\n');
await new Promise(r=>setImmediate(r));
assert.equal(sampler.latest().powerWatts,50);
const m=sampler.meter.start();t=1000;child.stdout.write('S 70000000 90 100 50 0 0 40000 1\n');await new Promise(r=>setImmediate(r));
t=2000;const began=Date.now();const e=await sampler.meter.stop(m);assert(Date.now()-began<50);
assert.equal(e.source,'amdgpu hwmon power1_average');assert.equal(e.energyJoules,130);
t=9000;assert.equal(sampler.latest(),null);                                          // stale stream -> fallback
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT, check=True, timeout=10)


def test_output_cap_32k_condition_binds_budgets_request_and_server_clamp():
    script = """
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {validateLocalCondition,localLoop,LOCAL_LIMITS,inputGuardrail} from './benchmarks/michael/local_transport/local_inference.mjs';
const limits32={inputTokens:212992,contextTokens:262144,outputTokens:32768};
let cap=32768,body=null,stats=null;
const server=createServer((req,res)=>{const parts=[];req.on('data',p=>parts.push(p));req.on('end',()=>{body=JSON.parse(Buffer.concat(parts));
 res.writeHead(200,{'content-type':'application/json'});
 res.end(JSON.stringify({id:req.headers['x-mtplx-request-id'],model:'m',usage:{prompt_tokens:10,completion_tokens:2,total_tokens:12},
  ...(stats===undefined?{}:{mtplx_stats:stats??{request_max_tokens:32768,server_max_response_tokens:cap,effective_max_tokens:cap,decode_lease_tokens:cap}}),
  choices:[{message:{role:'assistant',content:'done'},finish_reason:'stop'}]}));});});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const now=Date.now();
const c={synthetic:true,endpoint:`http://127.0.0.1:${server.address().port}/v1`,model:'m',limits:limits32,outputCap:32768,
 inputBound:'native-token-v19',requestSeconds:5,windowStartMs:now-1000,windowEndMs:now+60000,concurrency:1,grading:'after-window-release'};
validateLocalCondition(c);
assert.equal(inputGuardrail(c),212992);
assert.equal(inputGuardrail({deployment:'home-strix',inputBound:'server-context-v20',serverContextTokens:65536,outputCap:32768}),32768);
assert.throws(()=>validateLocalCondition({...c,limits:LOCAL_LIMITS}),/local_condition_denied/);       // labels must match the cap
assert.throws(()=>validateLocalCondition({...c,outputCap:65536}),/local_condition_denied/);
const run=()=>localLoop({condition:c,prompt:'p',tools:[],signal:new AbortController().signal,boundary:async()=>{},record:()=>{},execute:async()=>({})});
assert.equal((await run()).status,'completed');assert.equal(body.max_tokens,32768);
cap=16384;await assert.rejects(run,/local_server_output_cap_mismatch/);                               // silent server clamp stops
cap=32768;
const ok={request_max_tokens:32768,server_max_response_tokens:32768,effective_max_tokens:32768,decode_lease_tokens:32768};
for (const bad of [undefined,{},{...ok,effective_max_tokens:null},{...ok,effective_max_tokens:'32768'},
  {...ok,effective_max_tokens:16384},{...ok,decode_lease_tokens:16384},{...ok,request_max_tokens:16384},
  {...ok,server_max_response_tokens:undefined},{...ok,effective_max_tokens:32768.5}]) {
 stats=bad;await assert.rejects(run,/local_server_output_cap_mismatch/,JSON.stringify(bad));
}
stats=ok;assert.equal((await run()).status,'completed');
// The 16K (no outputCap) arm is unchanged: no cap evidence required.
const c16={...c,limits:LOCAL_LIMITS};delete c16.outputCap;stats=undefined;
assert.equal((await localLoop({condition:c16,prompt:'p',tools:[],signal:new AbortController().signal,boundary:async()=>{},record:()=>{},execute:async()=>({})})).status,'completed');
assert.equal(body.max_tokens,16384);
server.close();
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT, check=True, timeout=10)


def test_tool_call_id_rewrite_makes_per_response_ids_unique_and_keeps_history_consistent():
    script = """
import assert from 'node:assert/strict';
import {localLoop,LOCAL_LIMITS,validateLocalCondition} from './benchmarks/michael/local_transport/local_inference.mjs';
const base={endpoint:'http://127.0.0.1:9876/v1',synthetic:true,model:'synthetic-only',
 limits:LOCAL_LIMITS,requestSeconds:2,windowStartMs:0,windowEndMs:3600000,
 concurrency:1,grading:'after-window-release'};
assert.throws(()=>validateLocalCondition({...base,toolCallIdRewrite:'other'}),/local_condition_denied/);
const run=async condition=>{
 let turn=0;const executed=[];const bodies=[];
 const result=await localLoop({condition,prompt:'p',tools:[],signal:new AbortController().signal,
  boundary:async()=>{},record:()=>{},clock:()=>1000,
  execute:async(id,args)=>{executed.push(id);return {ok:true}},
  fetcher:async(url,options)=>{const body=JSON.parse(options.body);bodies.push(body);turn++;
   const message=turn<=2?{role:'assistant',content:null,tool_calls:[{id:'call_0',type:'function',
    function:{name:'mb_action',arguments:JSON.stringify({op:'read',path:'f'+turn})}}]}:{role:'assistant',content:'done'};
   return new Response(JSON.stringify({id:options.headers['x-mtplx-request-id'],model:'synthetic-only',
    usage:{prompt_tokens:10,completion_tokens:1,total_tokens:11},choices:[{message,finish_reason:'stop'}]}));}});
 return {result,executed,bodies};
};
const plain=await run(base);
assert.deepEqual(plain.executed,['call_0','call_0']);
const fixed=await run({...base,toolCallIdRewrite:'per-response-prefix'});
assert.equal(fixed.result.status,'completed');
assert.deepEqual(fixed.executed,['r1-call_0','r2-call_0']);
const history=fixed.bodies[2].messages;
const ids=history.filter(m=>m.role==='assistant'&&m.tool_calls).map(m=>m.tool_calls[0].id);
assert.deepEqual(ids,['r1-call_0','r2-call_0']);
assert.deepEqual(history.filter(m=>m.role==='tool').map(m=>m.tool_call_id),ids);
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT,
                   check=True, timeout=10)


def test_history_reasoning_drop_policy_omits_prior_reasoning_only_when_disclosed():
    script = """
import assert from 'node:assert/strict';
import {localLoop,LOCAL_LIMITS,validateLocalCondition} from './benchmarks/michael/local_transport/local_inference.mjs';
const base={endpoint:'http://127.0.0.1:9876/v1',synthetic:true,model:'synthetic-only',
 limits:LOCAL_LIMITS,requestSeconds:2,windowStartMs:0,windowEndMs:3600000,
 concurrency:1,grading:'after-window-release'};
assert.throws(()=>validateLocalCondition({...base,historyReasoning:'keep'}),/local_condition_denied/);
const run=async condition=>{
 let turn=0;const bodies=[];
 await localLoop({condition,prompt:'p',tools:[],signal:new AbortController().signal,
  boundary:async()=>{},record:()=>{},clock:()=>1000,execute:async()=>({ok:true}),
  fetcher:async(url,options)=>{bodies.push(JSON.parse(options.body));turn++;
   const message=turn===1?{role:'assistant',content:null,reasoning_content:'think',tool_calls:[{id:'c1',type:'function',
    function:{name:'mb_action',arguments:JSON.stringify({op:'read',path:'f'})}}]}:{role:'assistant',content:'done'};
   return new Response(JSON.stringify({id:options.headers['x-mtplx-request-id'],model:'synthetic-only',
    usage:{prompt_tokens:10,completion_tokens:1,total_tokens:11},choices:[{message,finish_reason:'stop'}]}));}});
 return bodies[1].messages.find(m=>m.role==='assistant');
};
assert.equal((await run(base)).reasoning_content,'think');
const dropped=await run({...base,historyReasoning:'drop-reasoning'});
assert.equal('reasoning_content' in dropped,false);
assert.equal(dropped.tool_calls[0].id,'c1');
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=api.packages.ROOT,
                   check=True, timeout=10)
