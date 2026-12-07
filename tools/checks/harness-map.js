(() => {
  const root = document.documentElement;
  const tabs = Array.from(document.querySelectorAll('.station'));
  const allStagesButton = document.querySelector('.all-stages');
  let activeTab = tabs[0];
  let allStages = false;

  function updateStages() {
    allStagesButton.setAttribute('aria-pressed', String(allStages));
    for (const tab of tabs) {
      const current = tab === activeTab;
      const panel = document.getElementById(tab.getAttribute('aria-controls'));
      tab.tabIndex = current ? 0 : -1;
      tab.setAttribute('aria-selected', String(current));
      panel.hidden = !allStages && !current;
      if (allStages && !current) {
        panel.removeAttribute('role');
        panel.removeAttribute('aria-labelledby');
        panel.tabIndex = -1;
      } else {
        panel.setAttribute('role', 'tabpanel');
        panel.setAttribute('aria-labelledby', tab.id);
        panel.tabIndex = 0;
      }
    }
  }

  function selectStage(tab) {
    activeTab = tab;
    allStages = false;
    updateStages();
    try { history.replaceState(null, '', tab.hash); } catch {}
  }

  const verticalMap = window.matchMedia('(max-width: 540px)');
  const tabList = document.querySelector('.stations');
  tabList.setAttribute('role', 'tablist');

  function updateOrientation() {
    const vertical = verticalMap.matches || root.dataset.design === 'console';
    tabList.setAttribute('aria-orientation', vertical ? 'vertical' : 'horizontal');
  }
  verticalMap.addEventListener('change', updateOrientation);
  updateOrientation();

  tabs.forEach((tab, index) => {
    tab.parentElement.setAttribute('role', 'presentation');
    tab.setAttribute('role', 'tab');
    tab.setAttribute('aria-controls', tab.hash.slice(1));
    tab.addEventListener('click', (event) => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      selectStage(tab);
    });
    tab.addEventListener('keydown', (event) => {
      if (event.key === ' ') {
        event.preventDefault();
        selectStage(tab);
        return;
      }
      const vertical = tabList.getAttribute('aria-orientation') === 'vertical';
      const next = vertical ? 'ArrowDown' : 'ArrowRight';
      const previous = vertical ? 'ArrowUp' : 'ArrowLeft';
      const offset = event.key === next ? 1 : -1;
      let target;
      if (event.key === 'Home') target = tabs[0];
      if (event.key === 'End') target = tabs[tabs.length - 1];
      if (event.key === next || event.key === previous) {
        target = tabs[(index + offset + tabs.length) % tabs.length];
      }
      if (!target) return;
      event.preventDefault();
      selectStage(target);
      target.focus();
    });
  });

  allStagesButton.addEventListener('click', () => {
    allStages = !allStages;
    updateStages();
  });

  function showLinkedStage() {
    const target = location.hash.slice(1);
    const tab = tabs.find((item) => item.getAttribute('aria-controls') === target);
    if (!tab) return;
    activeTab = tab;
    updateStages();
    const panel = document.getElementById(target);
    panel.scrollIntoView();
    panel.focus({ preventScroll: true });
  }

  window.addEventListener('hashchange', showLinkedStage);
  updateStages();

  const design = document.querySelector('#map-design');
  design.value = root.dataset.design;
  design.addEventListener('change', () => {
    root.dataset.design = design.value;
    updateOrientation();
    try { localStorage.setItem('harness-map-design', design.value); } catch {}
  });

  const appearance = document.querySelector('#appearance');
  appearance.value = root.dataset.theme || 'system';
  appearance.addEventListener('change', () => {
    const theme = appearance.value;
    if (theme === 'system') delete root.dataset.theme;
    else root.dataset.theme = theme;
    try {
      localStorage.setItem('harness-map-appearance', theme);
    } catch {}
  });

  for (const input of document.querySelectorAll('.filter input')) {
    const section = document.getElementById(input.dataset.scope);
    const groups = Array.from(section.querySelectorAll('.group'));
    const rows = Array.from(section.querySelectorAll('tbody tr, .steps details, .inv li'));
    const status = input.parentElement.querySelector('[role="status"]');

    function filterRows() {
      const terms = input.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
      let matched = 0;
      for (const row of rows) {
        const text = row.textContent.toLowerCase();
        row.hidden = !terms.every((term) => text.includes(term));
        if (!row.hidden) matched += 1;
      }
      for (const group of groups) {
        group.hidden = !group.querySelector('tbody tr:not([hidden]), .inv li:not([hidden])');
      }
      status.textContent = terms.length ? (matched ? matched + ' of ' + rows.length + ' shown' : 'No matches') : '';
    }

    input.addEventListener('input', filterRows);
    filterRows();
  }

  const links = Array.from(document.querySelectorAll('.index a'));
  const sections = links.map((link) => document.getElementById(link.hash.slice(1)));
  function markCurrentSection() {
    let current = 0;
    for (let index = 0; index < sections.length; index += 1) {
      if (sections[index].getBoundingClientRect().top <= 76) current = index;
    }
    if (window.scrollY > 0 && window.scrollY + window.innerHeight >= root.scrollHeight - 2) {
      current = sections.length - 1;
    }
    for (const [index, link] of links.entries()) {
      if (index === current) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    }
  }

  let pending = false;
  function onLayoutChange() {
    if (pending) return;
    pending = true;
    requestAnimationFrame(() => {
      markCurrentSection();
      pending = false;
    });
  }

  window.addEventListener('scroll', onLayoutChange, { passive: true });
  if ('ResizeObserver' in window) new ResizeObserver(onLayoutChange).observe(document.querySelector('main'));
  root.classList.add('map-ready');
  showLinkedStage();
  markCurrentSection();
})();
