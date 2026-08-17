#!/usr/bin/env python
"""Compact BOSS page operations over Kimi WebBridge.

This helper reads only visible DOM content. It does not call BOSS APIs.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from typing import Any


ENDPOINT = "http://127.0.0.1:10086/command"


LIST_CODE = r"""(() => {
  const visible = (e) => !!(e && (e.offsetWidth || e.offsetHeight || e.getClientRects().length));
  const clean = (s, n = 700) => String(s || '').replace(/\s+/g, ' ').trim().slice(0, n);
  const seen = new Set();
  const cards = [];
  for (const a of document.querySelectorAll('a[href*="/job_detail/"]')) {
    if (!visible(a) || seen.has(a.href)) continue;
    seen.add(a.href);
    const root = a.closest('.job-card-box,.job-card-wrapper,.job-list-item,li') || a.parentElement;
    const index = cards.length;
    a.setAttribute('data-codex-boss-card', String(index));
    cards.push({index, title: clean(a.innerText, 120), href: a.href, text: clean(root?.innerText)});
  }
  const body = clean(document.body?.innerText, 12000);
  const riskTerms = ['\u9a8c\u8bc1\u7801','\u6ed1\u5757\u9a8c\u8bc1','\u5b89\u5168\u9a8c\u8bc1','\u8d26\u53f7\u5f02\u5e38','\u5f02\u5e38\u6d41\u91cf','\u767b\u5f55\u5931\u6548'];
  return JSON.stringify({url: location.href, title: document.title, risk: riskTerms.filter(t => body.includes(t)), cards});
})()"""


INSPECT_CODE = r"""(() => {
  const visible = (e) => !!(e && (e.offsetWidth || e.offsetHeight || e.getClientRects().length));
  const clean = (s, n = 6500) => String(s || '').replace(/\s+/g, ' ').trim().slice(0, n);
  const firstText = (selectors, n = 300) => {
    for (const s of selectors) {
      const e = document.querySelector(s);
      if (visible(e) && clean(e.innerText, n)) return clean(e.innerText, n);
    }
    return '';
  };
  const detail = document.querySelector('.job-detail-container,.job-detail-body,.job-detail');
  const action = [...document.querySelectorAll('button,a')].find(e => {
    const t = clean(e.innerText, 20);
    return visible(e) && (t === '\u7acb\u5373\u6c9f\u901a' || t === '\u7ee7\u7eed\u6c9f\u901a');
  });
  document.querySelectorAll('[data-codex-boss-contact]').forEach(e => e.removeAttribute('data-codex-boss-contact'));
  if (action) action.setAttribute('data-codex-boss-contact', '1');
  const active = document.querySelector('.job-card-box.active a[href*="/job_detail/"],.job-card-wrapper.active a[href*="/job_detail/"],li.active a[href*="/job_detail/"]');
  const body = clean(document.body?.innerText, 15000);
  const riskTerms = ['\u9a8c\u8bc1\u7801','\u6ed1\u5757\u9a8c\u8bc1','\u5b89\u5168\u9a8c\u8bc1','\u8d26\u53f7\u5f02\u5e38','\u5f02\u5e38\u6d41\u91cf','\u767b\u5f55\u5931\u6548'];
  return JSON.stringify({
    page_url: location.href,
    job_url: active?.href || '',
    title: firstText(['.job-detail-info h1','.job-detail-info .name','.job-detail-container .name h1','.job-detail-container h1']),
    salary: firstText(['.job-detail-info .salary','.job-detail-container .salary'], 80),
    company: firstText(['.sider-company .company-info a','.job-detail-company a','.company-name'], 160),
    summary: firstText(['.job-detail-info','.job-detail-container .job-detail-info'], 500),
    jd: clean(detail?.innerText),
    action: action ? clean(action.innerText, 20) : '',
    contact_selector: action ? '[data-codex-boss-contact="1"]' : '',
    risk: riskTerms.filter(t => body.includes(t))
  });
})()"""


POST_CONTACT_CODE = r"""(() => {
  const visible = (e) => !!(e && (e.offsetWidth || e.offsetHeight || e.getClientRects().length));
  const clean = (s, n = 500) => String(s || '').replace(/\s+/g, ' ').trim().slice(0, n);
  const sentText = '\u5df2\u5411BOSS\u53d1\u9001\u6d88\u606f';
  const stayText = '\u7559\u5728\u6b64\u9875';
  const continueText = '\u7ee7\u7eed\u6c9f\u901a';
  const bodyText = clean(document.body?.innerText, 20000);
  const controls = [...document.querySelectorAll('button,a')].filter(visible);
  const stay = controls.find(e => clean(e.innerText, 20) === stayText);
  const proceed = controls.find(e => clean(e.innerText, 20) === continueText);
  document.querySelectorAll('[data-codex-boss-stay]').forEach(e => e.removeAttribute('data-codex-boss-stay'));
  const sent = bodyText.includes(sentText);
  if (sent && stay) stay.setAttribute('data-codex-boss-stay', '1');
  return JSON.stringify({
    sent_confirmation: sent,
    stay_available: !!(sent && stay),
    continue_available: !!(sent && proceed),
    stay_selector: sent && stay ? '[data-codex-boss-stay="1"]' : ''
  });
})()"""


def call(action: str, args: dict[str, Any], session: str) -> Any:
    payload = json.dumps(
        {"action": action, "args": args, "session": session},
        ensure_ascii=True,
        separators=(",", ":"),
    ).encode("ascii")
    request = urllib.request.Request(
        ENDPOINT,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        outer = json.loads(response.read().decode("utf-8"))
    if not outer.get("ok"):
        raise RuntimeError(json.dumps(outer.get("error", outer), ensure_ascii=False))
    data = outer.get("data")
    if action == "evaluate" and isinstance(data, dict) and data.get("type") == "string":
        return json.loads(data.get("value", "{}"))
    return data


def output(value: Any) -> None:
    json.dump(value, sys.stdout, ensure_ascii=False, separators=(",", ":"))
    print()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "command",
        choices=("list", "inspect", "click-card", "click-contact", "dismiss-sent-modal"),
    )
    parser.add_argument("--index", type=int)
    parser.add_argument("--session", default="boss-auto-apply")
    ns = parser.parse_args()
    try:
        if ns.command == "list":
            output(call("evaluate", {"code": LIST_CODE}, ns.session))
            return 0
        if ns.command == "inspect":
            output(call("evaluate", {"code": INSPECT_CODE}, ns.session))
            return 0
        if ns.command == "click-card":
            if ns.index is None or ns.index < 0:
                raise ValueError("--index must be a non-negative integer")
            selector = f'[data-codex-boss-card="{ns.index}"]'
            try:
                result = call("click", {"selector": selector}, ns.session)
            except RuntimeError:
                call("evaluate", {"code": LIST_CODE}, ns.session)
                result = call("click", {"selector": selector}, ns.session)
            output(result)
            return 0
        if ns.command == "dismiss-sent-modal":
            post = call("evaluate", {"code": POST_CONTACT_CODE}, ns.session)
            if not post.get("sent_confirmation"):
                output({"clicked": False, "error": "sent_modal_not_found"})
                return 3
            if not post.get("stay_available"):
                output({"clicked": False, "error": "stay_on_page_not_available", **post})
                return 3
            stayed = call("click", {"selector": post["stay_selector"]}, ns.session)
            output({"clicked": True, "stayed_on_page": True, "result": stayed})
            return 0
        current = call("evaluate", {"code": INSPECT_CODE}, ns.session)
        if current.get("risk"):
            output({"clicked": False, "error": "risk_prompt", "risk": current["risk"]})
            return 3
        if current.get("action") != "\u7acb\u5373\u6c9f\u901a":
            output({"clicked": False, "error": "contact_not_available", "action": current.get("action", "")})
            return 3
        initial = call("click", {"selector": current["contact_selector"]}, ns.session)
        time.sleep(0.9)
        post = call("evaluate", {"code": POST_CONTACT_CODE}, ns.session)
        stayed = False
        stay_result = None
        if post.get("sent_confirmation") and post.get("stay_available"):
            stay_result = call("click", {"selector": post["stay_selector"]}, ns.session)
            stayed = True
        output({
            "clicked": True,
            "initial": initial,
            "sent_confirmation": bool(post.get("sent_confirmation")),
            "stayed_on_page": stayed,
            "continue_available": bool(post.get("continue_available")),
            "stay_result": stay_result,
        })
        return 0
    except (ValueError, RuntimeError, urllib.error.URLError, json.JSONDecodeError) as exc:
        output({"ok": False, "error": str(exc)})
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
