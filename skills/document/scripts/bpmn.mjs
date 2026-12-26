// Draws a process in BPMN, from a short source file.
//
//   node bpmn.mjs name.json name      writes name-light.svg and name-dark.svg
//
// The source format is in ../references/tools.md. It needs Node and Chrome (set CHROME to
// its path if it is not found). It fetches bpmn-js once and installs nothing.
// bpmn-js is by bpmn.io. Its licence, in THIRD_PARTY_NOTICES.md, asks for the credit that
// each picture carries, so do not remove it.
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {execFileSync} from 'node:child_process';

const VERSION = '18.33.1';
// Of the bundle in that version, so that only the file that was looked at is ever run.
const SHA256 = 'c7147cb4c91da15162738a2cf2978b62b474e9c55f4ad283de61a3018b437e5f';
const COLUMN = 152, LANE = 170, LEFT = 30, CREDIT = 24;
// Who does a step: the person, what the project builds, what it borrows, what is already there.
const THEMES = {
  light: {paper: '#ffffff', ink: '#15211d', you: ['#1f56c4', '#e6eefc'], ours: ['#17704f', '#e0f2ea'],
          lent: ['#8a3d9e', '#f5e8f8'], given: ['#52625c', '#ffffff']},
  dark: {paper: '#101715', ink: '#e8efec', you: ['#8db2ff', '#1a2a4a'], ours: ['#6fd3a8', '#143328'],
         lent: ['#dba0ea', '#381f40'], given: ['#a3b3ad', '#101715']},
};
const WHO = ['you', 'ours', 'lent', 'given'];
const KINDS = {
  start: {tag: 'startEvent', w: 36, h: 36, letters: 32},
  task: {tag: 'task', w: 136, h: 84, letters: 48},
  question: {tag: 'exclusiveGateway', w: 54, h: 54, letters: 32},
  end: {tag: 'endEvent', w: 36, h: 36, letters: 32},
};

function need(truth, message) {
  if (!truth) throw new Error(message);
}

/** The source, checked, so that a mistake is named before Chrome is started. */
function read(file) {
  const p = JSON.parse(fs.readFileSync(file, 'utf8'));
  need(p.diagram_type === undefined || p.diagram_type === 'process',
       `${file} is a "${p.diagram_type}" drawing. Draw it with Archify.`);
  for (const key of ['lanes', 'steps', 'flows']) need(Array.isArray(p[key]) && p[key].length, `"${key}" is missing`);
  need(p.title, '"title" is missing');
  const id = /^[A-Za-z_][\w-]*$/;
  const lanes = new Map(), steps = new Map(), taken = new Set();
  for (const lane of p.lanes) {
    need(id.test(lane.id) && !lanes.has(lane.id), `lane id "${lane.id}" is missing, repeated or not a plain word`);
    need(typeof lane.label === 'string' && lane.label, `lane "${lane.id}": "label" is missing`);
    need(WHO.includes(lane.who), `lane "${lane.id}": "who" is one of ${WHO.join(', ')}`);
    lanes.set(lane.id, lane);
  }
  for (const step of p.steps) {
    need(id.test(step.id) && !steps.has(step.id), `step id "${step.id}" is missing, repeated or not a plain word`);
    need(lanes.has(step.lane), `step "${step.id}": there is no lane "${step.lane}"`);
    need(Object.hasOwn(KINDS, step.kind), `step "${step.id}": "kind" is one of ${Object.keys(KINDS).join(', ')}`);
    need(typeof step.label === 'string' && step.label, `step "${step.id}": "label" is missing`);
    need(step.label.length <= KINDS[step.kind].letters,
         `step "${step.id}": shorten the label to ${KINDS[step.kind].letters} letters, so that it fits`);
    need(Number.isInteger(step.col) && step.col >= 0, `step "${step.id}": "col" is a whole number from 0`);
    need(step.who === undefined || WHO.includes(step.who), `step "${step.id}": "who" is one of ${WHO.join(', ')}`);
    need(!taken.has(`${step.lane} ${step.col}`), `step "${step.id}": lane "${step.lane}" already has a step in column ${step.col}`);
    taken.add(`${step.lane} ${step.col}`);
    steps.set(step.id, step);
  }
  for (const [from, to] of p.flows) {
    for (const end of [from, to]) need(steps.has(end), `flow ${from} > ${to}: there is no step "${end}"`);
    const a = steps.get(from), b = steps.get(to);
    need(!((a.lane === b.lane || a.col === b.col) && p.flows.some(([x, y]) => x === to && y === from)),
         `the flows ${from} > ${to} and ${to} > ${from} would share one line. Move a step to another lane and column.`);
  }
  return p;
}

/** Where each step sits, and the corners of each line between them. */
function layout(p) {
  const row = new Map(p.lanes.map((lane, i) => [lane.id, i]));
  const boxes = new Map(p.steps.map(step => {
    const {w, h} = KINDS[step.kind];
    const x = LEFT + 20 + step.col * COLUMN + COLUMN / 2 - w / 2;
    const y = row.get(step.lane) * LANE + LANE / 2 - h / 2;
    return [step.id, {...step, x, y, w, h}];
  }));
  const route = (a, b) => {
    const ax = a.x + a.w / 2, ay = a.y + a.h / 2, bx = b.x + b.w / 2, by = b.y + b.h / 2;
    if (a.col === b.col) return [[ax, by > ay ? a.y + a.h : a.y], [ax, by > ay ? b.y : b.y + b.h]];
    const right = bx > ax, x = right ? a.x + a.w : a.x;
    if (a.lane === b.lane) return [[x, ay], [right ? b.x : b.x + b.w, ay]];
    return [[x, ay], [bx, ay], [bx, by > ay ? b.y : b.y + b.h]];
  };
  const ways = p.flows.map(([from, to]) => {
    const way = route(boxes.get(from), boxes.get(to));
    for (let i = 1; i < way.length; i++) {
      const [[x1, y1], [x2, y2]] = [way[i - 1], way[i]];
      for (const s of boxes.values()) {
        const crosses = Math.max(x1, x2) > s.x && Math.min(x1, x2) < s.x + s.w &&
                        Math.max(y1, y2) > s.y && Math.min(y1, y2) < s.y + s.h;
        need(s.id === from || s.id === to || !crosses, `the line ${from} > ${to} crosses "${s.id}". Move a step.`);
      }
    }
    return way.map(([x, y]) => ({x, y}));
  });
  return {boxes, ways};
}

/** The process as BPMN 2.0, with a place for every shape. Lines are added by bpmn-js. */
function toXml(p, boxes) {
  const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  const columns = Math.max(...p.steps.map(s => s.col)) + 1, width = columns * COLUMN + LEFT;
  const bounds = (x, y, w, h) => `<dc:Bounds x="${x}" y="${y}" width="${w}" height="${h}"/>`;
  const shape = (element, box, extra = '') =>
    `<bpmndi:BPMNShape id="${element}_di" bpmnElement="${element}"${extra}>${box}</bpmndi:BPMNShape>`;
  const lanes = p.lanes.map(lane => `<bpmn:lane id="lane_${lane.id}" name="${esc(lane.label)}">` +
    p.steps.filter(s => s.lane === lane.id).map(s => `<bpmn:flowNodeRef>step_${s.id}</bpmn:flowNodeRef>`).join('') +
    '</bpmn:lane>').join('');
  const steps = p.steps.map(s => `<bpmn:${KINDS[s.kind].tag} id="step_${s.id}" name="${esc(s.label)}"/>`).join('');
  const shapes = [
    shape('pool', bounds(-30, 0, width + 60, LANE * p.lanes.length), ' isHorizontal="true"'),
    ...p.lanes.map((lane, i) => shape(`lane_${lane.id}`, bounds(0, i * LANE, width + 30, LANE), ' isHorizontal="true"')),
    ...[...boxes.values()].map(b => shape(`step_${b.id}`, bounds(b.x, b.y, b.w, b.h))),
  ].join('');
  return '<?xml version="1.0" encoding="UTF-8"?>' +
    '<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL"' +
    ' xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI" xmlns:dc="http://www.omg.org/spec/DD/20100524/DC"' +
    ' id="definitions" targetNamespace="trellis">' +
    `<bpmn:collaboration id="collaboration"><bpmn:participant id="pool" name="${esc(p.title)}" processRef="process"/></bpmn:collaboration>` +
    `<bpmn:process id="process"><bpmn:laneSet id="lanes">${lanes}</bpmn:laneSet>${steps}</bpmn:process>` +
    `<bpmndi:BPMNDiagram id="diagram"><bpmndi:BPMNPlane id="plane" bpmnElement="collaboration">${shapes}</bpmndi:BPMNPlane></bpmndi:BPMNDiagram>` +
    '</bpmn:definitions>';
}

function checked(file) {
  const digest = crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
  need(digest === SHA256, `${file} is not the bpmn-js ${VERSION} that was expected. Delete it and run again.`);
  return file;
}

/** The bpmn-js bundle, fetched into the user's own cache the first time. BPMN_JS names another copy. */
function library() {
  if (process.env.BPMN_JS) return process.env.BPMN_JS;
  const cache = path.join(os.homedir(), '.cache', 'trellis');
  const file = path.join(cache, `bpmn-modeler-${VERSION}.js`);
  if (!fs.existsSync(file)) {
    fs.mkdirSync(cache, {recursive: true});
    const temp = fs.mkdtempSync(path.join(cache, 'fetch-'));
    execFileSync('curl', ['-fsSL', '-o', path.join(temp, 'bpmn.tgz'), `https://registry.npmjs.org/bpmn-js/-/bpmn-js-${VERSION}.tgz`]);
    execFileSync('tar', ['xzf', path.join(temp, 'bpmn.tgz'), '-C', temp, 'package/dist/bpmn-modeler.production.min.js']);
    fs.renameSync(path.join(temp, 'package/dist/bpmn-modeler.production.min.js'), file);
    fs.rmSync(temp, {recursive: true});
  }
  return checked(file);
}

/** Runs in Chrome: draws the process once in each theme. */
async function draw({xml, p, ways, themes}) {
  const result = document.querySelector('#result');
  try {
    const pictures = {};
    for (const [name, theme] of Object.entries(themes)) {
      const modeler = new BpmnJS({
        container: '#canvas',
        bpmnRenderer: {defaultFillColor: theme.paper, defaultStrokeColor: theme.ink, defaultLabelColor: theme.ink},
        textRenderer: {defaultStyle: {fontFamily: 'Arial, sans-serif', fontSize: 17, lineHeight: 1.2}, externalStyle: {fontSize: 17}},
      });
      await modeler.importXML(xml);
      const registry = modeler.get('elementRegistry'), modeling = modeler.get('modeling');
      p.flows.forEach(([from, to, label], i) => {
        const line = modeling.connect(registry.get(`step_${from}`), registry.get(`step_${to}`));
        modeling.updateWaypoints(line, ways[i]);
        if (!label) return;
        modeling.updateLabel(line, label);
        // Put the label beside the start of its line.
        const text = line.label, [a, b] = ways[i], down = a.x === b.x;
        const x = down ? a.x + 20 : a.x + (b.x > a.x ? 22 : -22), y = down ? a.y + 18 : a.y - 14;
        modeling.moveShape(text, {x: x - (text.x + text.width / 2), y: y - (text.y + text.height / 2)});
      });
      const lanes = Object.fromEntries(p.lanes.map(lane => [lane.id, lane.who]));
      for (const step of p.steps) {
        const [stroke, fill] = theme[step.who || lanes[step.lane]];
        modeling.setColor([registry.get(`step_${step.id}`)], {stroke, fill});
      }
      pictures[name] = (await modeler.saveSVG()).svg;
      modeler.destroy();
    }
    result.textContent = '@@' + btoa(unescape(encodeURIComponent(JSON.stringify(pictures)))) + '@@';
  } catch (error) {
    result.textContent = '!!' + error.message + '!!';
  }
}

function chrome(page) {
  const found = [process.env.CHROME, 'google-chrome', 'chromium', 'chromium-browser',
                 '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].filter(Boolean);
  for (const program of found) {
    try {
      return execFileSync(program, ['--headless', '--disable-gpu', '--no-sandbox',
        '--virtual-time-budget=10000', '--dump-dom', 'file://' + page],
        {maxBuffer: 1e8, stdio: ['ignore', 'pipe', 'ignore']}).toString();
    } catch (error) {
      if (error.code !== 'ENOENT') throw error;
    }
  }
  throw new Error('Chrome was not found. Set CHROME to its path.');
}

/** Paints the paper behind the drawing and adds the credit below it. */
function finish(svg, theme) {
  const box = svg.match(/viewBox="([-\d.]+) ([-\d.]+) ([\d.]+) ([\d.]+)"/);
  need(box, 'bpmn-js gave a picture with no size');
  const [x, y, width, height] = box.slice(1).map(Number), tall = height + CREDIT;
  const paper = `<rect x="${x}" y="${y}" width="${width}" height="${tall}" fill="${theme.paper}"/>`;
  const credit = `<a href="https://bpmn.io"><text x="${x + width - 8}" y="${y + tall - 8}" text-anchor="end" ` +
    `font-family="Arial, sans-serif" font-size="14" fill="${theme.ink}">Drawn with bpmn.io</text></a>`;
  return svg
    .replace(/(<svg[^>]*?) width="[\d.]+" height="[\d.]+" viewBox="[^"]*"([^>]*>)/,
             (_, start, end) => `${start} width="${width}" height="${tall}" viewBox="${x} ${y} ${width} ${tall}"${end}${paper}`)
    .replace(/<\/svg>\s*$/, `${credit}</svg>\n`);
}

function main(source, out) {
  need(source && out, 'usage: node bpmn.mjs name.json name');
  const p = read(source);
  const {boxes, ways} = layout(p);
  const data = JSON.stringify({xml: toXml(p, boxes), p, ways, themes: THEMES}).replace(/</g, '\\u003c');
  const lib = fs.realpathSync(library());
  const temp = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'bpmn-')));
  try {
    const page = path.join(temp, 'draw.html');
    fs.writeFileSync(page, '<meta charset="utf-8"><div id="canvas" style="width:1600px;height:900px"></div><pre id="result"></pre>' +
      `<script src="file://${lib}"></script><script>(${draw})(${data})</script>`);
    const dom = chrome(page);
    const failed = dom.match(/<pre id="result">!!([\s\S]*?)!!<\/pre>/);
    need(!failed, `bpmn-js could not draw it: ${failed?.[1]}`);
    const drawn = dom.match(/<pre id="result">@@([\w+/=]+)@@<\/pre>/);
    need(drawn, 'Chrome drew nothing');
    const pictures = JSON.parse(Buffer.from(drawn[1], 'base64'));
    for (const [name, theme] of Object.entries(THEMES)) fs.writeFileSync(`${out}-${name}.svg`, finish(pictures[name], theme));
  } finally {
    fs.rmSync(temp, {recursive: true, force: true});
  }
}

try {
  main(...process.argv.slice(2));
} catch (error) {
  console.error(`bpmn: ${error.message}`);
  process.exit(1);
}
