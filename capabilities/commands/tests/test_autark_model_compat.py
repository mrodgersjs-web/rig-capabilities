import json
from pathlib import Path
import subprocess
import unittest


class MirrorCompatibilityTests(unittest.TestCase):
    def test_candidate_on_isolated_listeners(self):
        candidate = Path(__file__).parents[1] / "autark-model-mirror.candidate.cjs"
        program = r"""
const fs=require('fs'),http=require('http'),vm=require('vm'),assert=require('assert');
(async()=>{
 let proxy, upstream, calls=[];
 const checks=[];
 const response=Buffer.from('data: {"synthetic":"AR_RIG_SYNTHETIC_QUERY_001"}\n\ndata: [DONE]\n\n');
 const close=server=>new Promise(resolve=>{
   if(!server||!server.listening)return resolve();
   server.closeAllConnections();server.close(resolve);
 });
 try {
  upstream=http.createServer(async(req,res)=>{
   const chunks=[];for await(const chunk of req)chunks.push(chunk);
   calls.push(Buffer.concat(chunks));
   assert.equal(req.headers.authorization,'Bearer synthetic-upstream');
   res.writeHead(200,{'Content-Type':'text/event-stream'});
   res.write(response.subarray(0,11));res.write(response.subarray(11,29));res.end(response.subarray(29));
  });
  await new Promise(resolve=>upstream.listen(0,'127.0.0.1',resolve));
  const route={baseUrl:'http://127.0.0.1:'+upstream.address().port+'/v1',models:[{id:'synthetic-model'}],source:'synthetic',apiKey:'synthetic-upstream'};
  const config={port:0,routes:{'aside-chatgpt-pool':route,'aside-mimo':route}};
  const sandbox={__dirname:'/synthetic-fixture',Buffer,URL,AbortSignal,fetch,console:{log:()=>{}},require:name=>{
   if(name==='fs')return{existsSync:()=>true,readFileSync:path=>path.endsWith('/routes.json')?JSON.stringify(config):'synthetic-inbound',writeFileSync:()=>{throw Error('Unexpected write')}};
   if(name==='http')return{createServer:handler=>(proxy=http.createServer(handler))};
   return require(name);
  }};
  vm.runInNewContext(fs.readFileSync(process.argv[1],'utf8'),sandbox);
  if(!proxy.listening)await new Promise(resolve=>proxy.once('listening',resolve));
  const base='http://127.0.0.1:'+proxy.address().port;
  const parameters={type:'object',properties:{name:{type:'string',minLength:1,maxLength:120},args:{type:'object'}},required:['name'],additionalProperties:false};
  const cases=[
   ['missing strict','aside-chatgpt-pool','/v1/chat/completions','tools__call',undefined,true],
   ['explicit true','aside-chatgpt-pool','/v1/chat/completions','tools__call',true,false],
   ['explicit false','aside-chatgpt-pool','/v1/chat/completions','tools__call',false,false],
   ['explicit null','aside-chatgpt-pool','/v1/chat/completions','tools__call',null,false],
   ['direct tool','aside-chatgpt-pool','/v1/chat/completions','app__synthetic-memory__memory_search_knowledge',undefined,false],
   ['other account','aside-mimo','/v1/chat/completions','tools__call',undefined,false],
   ['Responses path','aside-chatgpt-pool','/v1/responses','tools__call',undefined,false],
   ['wrong wire name','aside-chatgpt-pool','/v1/chat/completions','tools_call',undefined,false]
  ];
  for(const[label,account,path,name,strict,changed]of cases){
   const fn={name,parameters};if(strict!==undefined)fn.strict=strict;
   const payload={model:'synthetic-model',stream:true,tools:[{type:'function',function:fn}]};
   const raw=Buffer.from(JSON.stringify(payload,null,2));
   const expected=JSON.parse(raw);if(changed)expected.tools[0].function.strict=false;
   const result=await fetch(base+'/'+account+path,{method:'POST',headers:{Authorization:'Bearer synthetic-inbound','Content-Type':'application/json'},body:raw});
   assert.equal(result.status,200,label);
   assert.deepStrictEqual(Buffer.from(await result.arrayBuffer()),response,label+' response bytes');
   const forwarded=calls[calls.length-1];
   assert.deepStrictEqual(JSON.parse(forwarded),expected,label+' request semantics');
   assert.deepStrictEqual(JSON.parse(forwarded).tools[0].function.parameters,parameters,label+' schema unchanged');
   if(!changed)assert.deepStrictEqual(forwarded,raw,label+' request bytes unchanged');
   checks.push(label);
  }
  const ownUndefined={model:'synthetic-model',tools:[{type:'function',function:{name:'tools__call',strict:undefined,parameters}}]};
  assert.equal(sandbox.preserveAutarkWrapperMode(ownUndefined,'aside-chatgpt-pool','/v1/chat/completions'),false);
  assert.ok(Object.hasOwn(ownUndefined.tools[0].function,'strict'));checks.push('own undefined preserved');
  const before=calls.length;
  let result=await fetch(base+'/aside-chatgpt-pool/v1/chat/completions',{method:'POST',headers:{Authorization:'Bearer wrong-synthetic'},body:'{}'});
  assert.equal(result.status,401);await result.text();assert.equal(calls.length,before);checks.push('authentication unchanged');
  result=await fetch(base+'/aside-chatgpt-pool/v1/chat/completions',{method:'POST',headers:{Authorization:'Bearer synthetic-inbound'},body:'{"model":"not-allowlisted"}'});
  assert.equal(result.status,400);await result.text();assert.equal(calls.length,before);checks.push('allowlist unchanged');
 } finally {await close(proxy);await close(upstream);}
 assert.ok(!proxy.listening&&!upstream.listening);
 process.stdout.write(JSON.stringify({checks,listeners_cleaned:true}));
})().catch(error=>{process.stderr.write(error.stack);process.exitCode=1;});
"""
        result = subprocess.run(["node", "-e", program, str(candidate)], capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = json.loads(result.stdout)
        self.assertEqual(len(evidence["checks"]), 11)
        self.assertTrue(evidence["listeners_cleaned"])
        print(json.dumps(evidence))


if __name__ == "__main__":
    unittest.main()
