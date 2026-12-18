import { mkdir, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';

export const login = 'Subhadip-Paul2006';
export const upstreams = [
  ['ragleap/ragleap-core', 'RagLeap Core'],
  ['ali0786mehdi/OpenFlow', 'OpenFlow'],
  ['FarukValjevac/pq-readiness', 'PQ Readiness'],
];
const pageInfo = 'pageInfo { hasNextPage endCursor }';
const languageFields = `${pageInfo} edges { size node { name color } }`;
const issueFields = `id state stateReason repository { nameWithOwner }
  timelineItems(last: 1, itemTypes: [CLOSED_EVENT]) {
    nodes { ... on ClosedEvent { closer { ... on PullRequest { id } } } }
  }`;
export async function graph(query, variables = {}) {
  if (!process.env.GH_TOKEN) throw new Error('GH_TOKEN is required (the workflow supplies its built-in token).');
  const response = await fetch('https://api.github.com/graphql', {
    method: 'POST',
    headers: { Authorization: `Bearer ${process.env.GH_TOKEN}`, 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify({ query, variables }),
    signal: AbortSignal.timeout(25_000),
  });
  const payload = await response.json();
  if (!response.ok || payload.errors?.length || !payload.data) {
    throw new Error(`GitHub API ${response.status}: ${payload.errors?.map(({message}) => message).join('; ') ?? payload.message ?? 'no data'}`);
  }
  return payload.data;
}
export async function* pages(load) {
  let cursor = null;
  const seen = new Set();
  while (true) {
    const page = await load(cursor);
    yield page;
    if (!page.pageInfo.hasNextPage) return;
    cursor = page.pageInfo.endCursor;
    if (!cursor || seen.has(cursor)) throw new Error('GitHub pagination cursor did not advance.');
    seen.add(cursor);
  }
}
export function languageShares(edges) {
  const groups = new Map();
  for (const {size, node: {name, color}} of edges) {
    if (!Number.isSafeInteger(size) || size < 0) throw new Error(`Invalid language size for ${name}`);
    if (size === 0) continue;
    const old = groups.get(name);
    groups.set(name, {name, color: /^#[a-f\d]{6}$/i.test(color ?? '') ? color : '#ddbb7f', bytes: (old?.bytes ?? 0) + size});
  }
  const sum = [...groups.values()].reduce((n, {bytes}) => n + bytes, 0);
  return [...groups.values()].sort((a,b) => b.bytes - a.bytes || a.name.localeCompare(b.name, 'en'))
    .map(row => ({...row, share: 100 * row.bytes / sum}));
}
export function verifiedResolutions(repo, prRows) {
  const ids = new Set();
  for (const {id: pr, merged, issues} of prRows) {
    if (!merged) continue;
    for (const issue of issues) {
      if (issue.state === 'CLOSED' && issue.stateReason === 'COMPLETED'
          && issue.repository.nameWithOwner.toLowerCase() === repo.toLowerCase()
          && issue.timelineItems.nodes.at(-1)?.closer?.id === pr) ids.add(issue.id);
    }
  }
  return ids.size;
}

async function queryProfile(request) {
  return (await request(`query($login: String!) {
    user(login: $login) {
      repositories(first: 1, ownerAffiliations: [OWNER], privacy: PUBLIC) { totalCount }
      contributionsCollection {
        totalCommitContributions restrictedContributionsCount contributionCalendar { totalContributions }
      }
    }
  }`, {login})).user;
}
async function queryLanguages(request) {
  const all = [];
  for await (const page of pages(async cursor => (await request(`query($login: String!, $cursor: String) {
    user(login: $login) {
      repositories(first: 20, after: $cursor, ownerAffiliations: [OWNER], privacy: PUBLIC, isFork: false) {
        ${pageInfo} nodes { id languages(first: 20) { ${languageFields} } }
      }
    }
  }`, {login, cursor})).user.repositories)) {
    for (const {id, languages} of page.nodes) {
      if (!languages) continue;
      all.push(...languages.edges);
      if (!languages.pageInfo.hasNextPage) continue;
      for await (const extra of pages(async cursor => (await request(`query($id: ID!, $cursor: String) {
        node(id: $id) { ... on Repository { languages(first: 100, after: $cursor) { ${languageFields} } } }
      }`, {id, cursor: cursor ?? languages.pageInfo.endCursor})).node.languages)) all.push(...extra.edges);
    }
  }
  return languageShares(all);
}
async function issueSearchCounts(request) {
  const fields = upstreams.map((_, i) => `issues${i}: search(query: $i${i}, type: ISSUE) { issueCount }`).join('\n');
  const args = upstreams.map((_, i) => `$i${i}: String!`).join(', ');
  const vars = Object.fromEntries(upstreams.map(([repo], i) => [`i${i}`, `is:issue is:public author:${login} repo:${repo}`]));
  return request(`query($all: String!, $merged: String!, ${args}) {
    opened: search(query: $all, type: ISSUE) { issueCount }
    merged: search(query: $merged, type: ISSUE) { issueCount }
    ${fields}
  }`, {all: `is:pr is:public author:${login}`, merged: `is:pr is:public is:merged author:${login}`, ...vars});
}
async function queryUpstream(request, repo) {
  const search = `is:pr is:public author:${login} repo:${repo}`;
  const prs = [];
  let count;
  for await (const page of pages(async cursor => (await request(`query($search: String!, $cursor: String) {
    search(query: $search, type: ISSUE, first: 25, after: $cursor) {
      ${pageInfo} issueCount nodes { ... on PullRequest { id merged } }
    }
  }`, {search, cursor})).search)) {
    count = page.issueCount;
    prs.push(...page.nodes);
  }
  if (new Set(prs.map(pr => pr?.id)).size !== count || prs.length !== count || prs.some(pr => !pr?.id)) {
    throw new Error(`Incomplete PR results for ${repo} (GitHub search limit or concurrent indexing).`);
  }
  for (const pr of prs.filter(p => p.merged)) {
    pr.issues = [];
    for await (const page of pages(async cursor => (await request(`query($id: ID!, $cursor: String) {
      node(id: $id) { ... on PullRequest {
        closingIssuesReferences(first: 20, after: $cursor) {
          ${pageInfo} nodes { ${issueFields} }
        }
      } }
    }`, {id: pr.id, cursor})).node.closingIssuesReferences)) pr.issues.push(...page.nodes.filter(Boolean));
  }
  return {opened: count, merged: prs.filter(p => p.merged).length, resolved: verifiedResolutions(repo, prs)};
}
export async function collect(request = graph) {
  const profile = await queryProfile(request);
  const counts = await issueSearchCounts(request);
  const contributions = profile.contributionsCollection;
  const cards = {
    contributions: Math.max(0, contributions.contributionCalendar.totalContributions - contributions.restrictedContributionsCount),
    commits: contributions.totalCommitContributions,
    repos: profile.repositories.totalCount,
    opened: counts.opened.issueCount,
    merged: counts.merged.issueCount,
  };
  const leagues = [];
  for (const [i, [repo, name]] of upstreams.entries()) {
    const numbers = await queryUpstream(request, repo);
    const issuesOpened = counts[`issues${i}`].issueCount;
    leagues.push({repo, name, ...numbers, issuesOpened, total: numbers.opened + issuesOpened});
  }
  return {cards, leagues, languages: await queryLanguages(request)};
}

const xml = value => String(value).replace(/[<>&"']/g, c => ({'<': '&lt;', '>': '&gt;', '&': '&amp;', '"': '&quot;', "'": '&apos;'}[c]));
const num = n => Number.isInteger(n) ? n.toLocaleString('en-US') : '—';
const statValue = n => typeof n === 'string' ? (n.length > 20 ? n.slice(0, 19) + '…' : n) : num(n);
const font = 'font-family="system-ui,Segoe UI,sans-serif"';
const fill = '#fbebcb';
const gold = '#e5b96c';
const label = '#c8b59c';
const ink = '#191615';
const card = '#28221e';
const border = '#5c4435';
const W = 820;
const text = (x,y,value,size,opts = '') => `<text x="${x}" y="${y}" font-size="${size}" ${opts}>${xml(value)}</text>`;
const rect = (x,y,w,h,r,color,opts = '') => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${color}" ${opts}/>`;
const shell = (title, sub, height, body) => `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${height}" viewBox="0 0 ${W} ${height}" role="img">
<title>${xml(title)}</title><desc>${xml(sub)}</desc>
<style>.reduced{display:none}@media(prefers-reduced-motion:reduce){.scout{display:none}.reduced{display:inline}}</style>
<g ${font} fill="${fill}">
${rect(1,1,W-2,height-2,16,ink,`stroke="${border}" stroke-width="2"`)}
${rect(21,21,5,42,2,gold)}
${text(36,40,title,22,'font-weight="800" letter-spacing="1"')}
${text(36,60,sub,13,`fill="${label}"`)}
${body}
</g></svg>\n`;
function cardMetric(title, val, x, y) {
  return rect(x,y,247,65,10,card,`stroke="${border}"`) + text(x+15,y+23,title,13,`fill="${label}"`) +
    text(x+15,y+48,statValue(val),24,`font-weight="800" fill="${gold}"`);
}

export function renderAssets({cards, leagues, languages}) {
  const stats = [
    ['Contributions · last year', cards.contributions],
    ['Commits · last year', cards.commits],
    ['Public repos · including forks', cards.repos],
    ['Public PRs opened · all time', cards.opened],
    ['Public PRs merged · all time', cards.merged],
    ['Most-used language · by bytes', languages?.[0]?.name ?? (languages?.length === 0 ? 'None' : undefined)],
  ];
  const statsSub = stats.some(([,n]) => n == null) ? 'Public GitHub snapshot · — = pending first refresh' : 'Public GitHub activity · forks only included in repo count';
  const statsSvg = shell('VILLAGE SCOREBOARD', statsSub, 232,
    stats.map(([name,val],i) => cardMetric(name,val,22 + (i%3)*264,80+Math.floor(i/3)*73)).join('\n'));

  const active = languages?.length ?? 0;
  const cut = Math.ceil(active/2);
  const chartRows = active ? languages.map(({name, share, color},i) => {
    const x = 24 + (i >= cut ? 394 : 0);
    const y = 100 + (i % cut) * 40;
    const display = name.length > 33 ? name.slice(0,30) + '…' : name;
    const percentage = share < .1 ? '<0.1%' : share.toFixed(1) + '%';
    const width = Math.max(1, Number((373 * share / 100).toFixed(2)));
    const scout = `<path d="M-5,0 v-3 l2,-2 h6 l2,2 v3 z" fill="${color}" stroke="#fbebcb" stroke-width="1"/><path d="M-3,-5 v-3 h6 v3 m-4,2 h2" fill="none" stroke="#fbebcb" stroke-width="1"/>`;
    return `<g><title>${xml(name)}: ${xml(percentage)}</title>
    ${text(x,y,display,13)}
    ${text(x+373,y,percentage,12,`fill="${label}" text-anchor="end"`)}
    ${rect(x,y+9,373,4,2,card)}
    ${rect(x,y+9,width,4,2,color)}
    <g transform="translate(${x} ${y+9})"><g class="scout">
    <animateTransform attributeName="transform" type="translate" values="0 0;${width} 0;${width} 0;0 0" keyTimes="0;0.5;0.86;1" dur="${3.6 + (i % 5) * 0.2}s" repeatCount="indefinite"/>
    ${scout}</g><g class="reduced" transform="translate(${width} 0)">${scout}</g></g>
    </g>`;
  }).join('\n') : text(36,104,languages ? 'No language bytes reported by GitHub.' : 'Language shares populate after the first GitHub refresh.',15,`fill="${label}"`);
  const languageSvg = shell('LANGUAGE INVENTORY', 'Share of GitHub Linguist bytes in owned public non-fork repositories',
    active ? 93+cut*40 : 130, chartRows);

  const headers = [['Upstream',36],['PRs opened',350],['PRs merged',500],['Issues resolved',631],['Contributions',777]];
  const clan = leagues.map((r,i) => {
    const y = 110+i*46;
    return rect(22,y-12,776,38,7,card,`stroke="${border}"`) + text(36,y+12,r.name,17,'font-weight="700"') +
      [[r.opened,350],[r.merged,500],[r.resolved,631],[r.total,777]].map(([n,x]) =>
        text(x,y+12,num(n),17,`fill="${gold}" text-anchor="end" font-weight="750"`)).join('');
  }).join('\n');
  const clansSvg = shell('CLAN WAR RECORD', leagues.some(r => r.resolved == null || r.total == null) ?
    'Selected upstreams · all time · — = pending first refresh' : 'Selected upstreams · public activity · all time',
    239, headers.map(([name,x],i) => text(x,88,name,12,`fill="${label}"${i ? ' text-anchor="end"' : ''}`)).join('') + clan);
  return {
    'github-stats.svg': statsSvg,
    'languages.svg': languageSvg,
    'clan-war-log.svg': clansSvg,
  };
}

export async function writeAssets(snapshot, dir = 'assets/village') {
  await mkdir(dir, {recursive:true});
  await Promise.all(Object.entries(renderAssets(snapshot)).map(([name, svg]) => writeFile(`${dir}/${name}`, svg)));
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  await writeAssets(await collect());
}
