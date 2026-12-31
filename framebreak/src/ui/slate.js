// Overlay menus written on a clapperboard: pause, results, options, controls, credits. Real buttons, so keyboard, pad, touch and screen readers all work.
export class Slate {
  constructor(root, audio) { this.root = root; this.audio = audio; this.el = document.createElement('section'); this.el.className = 'slate'; this.el.hidden = true; root.append(this.el); this.stack = [] }
  get open() { return !this.el.hidden }
  /** menu: { title, sub, items:[{label, value(), left(), right(), act(), hint, off}], body(html), back(), wide } */
  show(menu, sel = 0) {
    this.menu = menu; this.el.hidden = false; this.el.className = 'slate' + (menu.wide ? ' wide' : ''); this.el.setAttribute('role', 'dialog'); this.el.setAttribute('aria-label', menu.title); this.el.innerHTML = `<div class="clap" aria-hidden="true"><i></i></div><header><h2></h2><p></p></header><div class="body"></div><ul></ul><footer></footer>`
    this.el.querySelector('h2').textContent = menu.title; this.el.querySelector('header p').textContent = menu.sub || ''; const b = this.el.querySelector('.body'); if (menu.body) b.innerHTML = menu.body; else b.remove(); this.ul = this.el.querySelector(':scope > ul'); this.foot = this.el.querySelector('footer')
    menu.items.forEach((it, i) => { const li = document.createElement('li'), bt = document.createElement('button'); bt.type = 'button'; bt.disabled = !!it.off; bt.addEventListener('click', e => { this.sel = i; const way = e.target.closest('[data-way]')?.dataset.way; if (way && it[way]) it[way](); else (it.act || it.right)?.(); this.audio?.play('ui_ok', { gain: .6 }); this.sync() }); bt.addEventListener('pointerenter', () => this.move(i)); li.append(bt); this.ul.append(li) })
    this.sel = Math.max(0, Math.min(menu.items.length - 1, sel)); this.sync(); requestAnimationFrame(() => this.el.classList.add('in')); return this
  }
  sync() { if (!this.menu) return; [...this.ul.children].forEach((li, i) => { const it = this.menu.items[i], b = li.firstChild; b.innerHTML = '<span class="lab"></span>' + (it.value ? '<span class="val"></span>' : ''); b.firstChild.textContent = it.label; if (it.value && it.left) { const v = b.lastChild; v.innerHTML = '<i data-way="left">‹</i><span></span><i data-way="right">›</i>'; v.children[1].textContent = it.value() } else if (it.value) b.lastChild.textContent = it.value(); b.classList.toggle('on', i === this.sel); if (i === this.sel && document.activeElement !== b) b.focus({ preventScroll: true }) }); this.foot.textContent = this.menu.items[this.sel]?.hint || '' }
  move(i) { const n = this.menu.items.length; i = (i + n) % n; if (i === this.sel) return; this.sel = i; this.audio?.play('ui_move', { gain: .5 }); this.sync() }
  event(a) {
    const it = this.menu.items[this.sel]; if (a === 'up' || a === 'down') { let i = this.sel, n = this.menu.items.length; do i = (i + (a === 'up' ? -1 : 1) + n) % n; while (this.menu.items[i].off && i !== this.sel); this.move(i) } else if (a === 'left' && it.left) { it.left(); this.audio?.play('ui_move', { gain: .5 }); this.sync() } else if (a === 'right' && it.right) { it.right(); this.audio?.play('ui_move', { gain: .5 }); this.sync() } else if (a === 'ok') { this.audio?.play('ui_ok', { gain: .7 }); (it.act || it.right)?.(); this.sync() } else if (a === 'back' || a === 'start') { this.audio?.play('ui_back', { gain: .6 }); this.menu.back?.() }
  }
  hide() { this.el.hidden = true; this.el.classList.remove('in'); this.menu = null }
}
