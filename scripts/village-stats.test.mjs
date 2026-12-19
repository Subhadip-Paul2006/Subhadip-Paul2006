import { test } from 'node:test';
import assert from 'node:assert/strict';
import { collect, languageShares, pages, renderAssets, verifiedResolutions } from './village-stats.mjs';

const edge = (name,size,color = '#aabbcc') => ({size,node:{name,color}});
const resolved = (id, closer = 'P', repo = 'o/r', state = 'CLOSED', stateReason = 'COMPLETED') => ({
  id, state, stateReason, repository: {nameWithOwner: repo}, timelineItems:{nodes:[{closer: closer && {id:closer}}]},
});
const page = (data = {}, next = null) => ({...data,pageInfo:{hasNextPage: Boolean(next),endCursor: next}});

test('language shares add bytes across repos, include tiny languages and sanitize colors', () => {
  const rows = languageShares([edge('Python',600),edge('Rust',96),edge('Python',400),edge('Makefile',1,'url(#evil)'),edge('Ignored',0)]);
  assert.deepEqual(rows.map(r => [r.name,r.bytes]),[['Python',1000],['Rust',96],['Makefile',1]]);
  assert.ok(Math.abs(rows.reduce((sum,{share}) => sum+share,0)-100)<1e-9);
  assert.equal(rows[2].color,'#ddbb7f');
  assert.throws(() => languageShares([edge('Bad',-1)]),/Invalid language size/);
});

test('only completed same-repo issues actually closed by the merged PR count, once', () => {
  const both = [resolved('yes'),resolved('yes'),resolved('other','otherPr'),resolved('manual',null),
    resolved('cross','P','o/not-r'),resolved('wont','P','o/r','CLOSED','NOT_PLANNED'),
    resolved('reopened','P','o/r','OPEN','REOPENED')];
  assert.equal(verifiedResolutions('O/R',[{id:'P',merged:true,issues:both},{id:'U',merged:false,issues:[resolved('no','U')]}]),1);
});

test('detect a repeated pagination cursor instead of producing a partial result', async () => {
  await assert.rejects(async () => { for await (const _ of pages(async () => page({},'same'))) void _; },/did not advance/);
});

test('collect whole public snapshot across multiple repository/language/search pages', async () => {
  const calls = [];
  async function mock(query, v) {
    calls.push(v);
    if (query.includes('contributionsCollection')) return {user:{repositories:{totalCount:9},contributionsCollection:{
      contributionCalendar:{totalContributions:57}, restrictedContributionsCount:7, totalCommitContributions:23,
    }}};
    if (query.includes('issues0:')) return {opened:{issueCount:20},merged:{issueCount:10},
      issues0:{issueCount:1},issues1:{issueCount:2},issues2:{issueCount:0}};
    if (query.includes('issueCount nodes')) {
      const main = v.search.includes('ragleap-core');
      return {search: main ? (v.cursor ? page({issueCount:2,nodes:[{id:'Q',merged:false}]})
        : page({issueCount:2,nodes:[{id:'P',merged:true}]},'prs-more')) : page({issueCount:0,nodes:[]})};
    }
    if (query.includes('closingIssuesReferences')) return {node:{closingIssuesReferences: page({nodes:[
      resolved('I1','P','ragleap/ragleap-core'),
    ]})}};
    if (query.includes('ownerAffiliations')) return {user:{repositories: v.cursor ?
      page({nodes:[{id:'R2',languages:page({edges:[edge('Python',10)]})}]}) :
      page({nodes:[{id:'R1',languages:page({edges:[edge('Rust',10)]},'languages-more')}]},'repos-more')}};
    if (query.includes('... on Repository')) {
      assert.equal(v.cursor,'languages-more');
      return {node:{languages:page({edges:[edge('Python',10)]})}};
    }
    throw Error('Unexpected query: '+query);
  }
  const result = await collect(mock);
  assert.deepEqual(result.cards,{contributions:50,commits:23,repos:9,opened:20,merged:10});
  assert.deepEqual(result.leagues[0],{repo:'ragleap/ragleap-core',name:'RagLeap Core',
    opened:2,merged:1,resolved:1,issuesOpened:1,total:3});
  assert.equal(result.leagues[1].total,2);
  assert.deepEqual(result.languages.map(x => x.bytes),[20,10]);
  assert.ok(calls.some(x => x.cursor === 'prs-more'));
  assert.ok(calls.some(x => x.cursor === 'repos-more'));
});

test('SVG rendering escapes text, distinguishes unavailable / zero, covers all rows', () => {
  const result = renderAssets({cards:{repos:0,opened:2,merged:1},leagues:[
    {name:'One & Two',opened:2,merged:1,resolved:0,total:2},
  ],languages:[{name:'A<&',color:'#aabbcc',share:.01}]});
  assert.deepEqual(Object.keys(result), ['github-stats.svg','languages.svg','clan-war-log.svg']);
  assert.match(result['github-stats.svg'], />0<\/text>/);
  assert.match(result['github-stats.svg'], /pending first refresh/);
  assert.match(result['languages.svg'], /A&lt;&amp;/);
  assert.match(result['languages.svg'], /&lt;0\.1%/);
  assert.match(result['languages.svg'], /class="scout"/);
  assert.match(result['languages.svg'], /prefers-reduced-motion:reduce/);
  assert.match(result['languages.svg'], /animateTransform[^>]*values="0 0;1 0;1 0;0 0"/);
  assert.match(result['github-stats.svg'], /A&lt;&amp;/);
  assert.match(result['clan-war-log.svg'], /One &amp; Two/);
});
