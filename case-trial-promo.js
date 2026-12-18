/* Public fictional investigation experience for prospective members. */
(() => {
  'use strict';

  for (const [id, promoId] of [['member-guide','investigation-trial'], ['recruitment','recruitment-trial']]) {
    const section = document.getElementById(id);
    if (!section || document.getElementById(promoId)) continue;
    const card = document.createElement('aside');
    card.className = 'trial-promo';
    card.id = promoId;
    const copy = document.createElement('div');
    const label = document.createElement('span');
    label.className = 'mono';
    label.textContent = 'TR-017  /  PRACTICE CASE';
    const title = document.createElement('h3');
    title.textContent = 'The Second Tide';
    const description = document.createElement('p');
    description.textContent = 'Inspect eight fictional evidence files, challenge a witness account and reconstruct the timeline of a maritime anomaly. Get a feel for UIU casework before deciding whether to join.';
    const note = document.createElement('p');
    note.className = 'trial-fineprint';
    note.textContent = 'About 10–15 minutes · Hints available · Practice only';
    const link = document.createElement('a');
    link.href = './case-trial.html';
    link.className = 'button';
    link.textContent = 'Try the case';
    copy.append(label, title, description, note);
    card.append(copy, link);
    if (id === 'recruitment') { section.append(card); continue; }
    const anchor = section.querySelector('.section-head') || section.querySelector('h2')?.nextElementSibling;
    if (anchor) anchor.after(card); else section.prepend(card);
  }
})();
