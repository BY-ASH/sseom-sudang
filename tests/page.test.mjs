// 만들어진 게임 화면(index.html)이 열릴 수 있는 상태인지 검사해요. 실행: node --test
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import vm from 'node:vm';

const root = new URL('../', import.meta.url);
const read = (p) => readFileSync(new URL(p, root), 'utf8');
const html = read('index.html');

test('대본과 그림이 채워져 있다', () => {
  for (const mark of ['/*STORY*/', '/*ART*/', '/*META*/', '/*REMAP*/']) assert.ok(!html.includes(mark), mark);
});

test('화면 코드에 문법 오류가 없다', () => {
  const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
  assert.ok(scripts.length > 0);
  for (const [, code] of scripts) new vm.Script(code);
});

test('음악과 영상 파일이 있다', () => {
  const files = [...html.matchAll(/art\/video\/[\w.-]+\.mp4/g)].map((m) => m[0]);
  const names = html.match(/'art\/audio\/'\+f\+'\.mp3'/) ? ['bgm_01_cafe_lofi', 'bgm_02_night_lounge_jazz', 'bgm_03_sunset_piano'] : [];
  assert.ok(files.length && names.length);
  for (const f of [...files, ...names.map((n) => `art/audio/${n}.mp3`)]) assert.ok(existsSync(new URL(f, root)), f);
});

test('링크를 보낼 때 제목·설명·그림이 보인다', () => {
  for (const page of [html, read('tools/template.html')]) {
    for (const p of ['og:title', 'og:description', 'og:image']) assert.ok(page.includes(`property="${p}"`), p);
  }
});
