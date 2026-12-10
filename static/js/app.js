function initializeCustomSelects() {
    const instances = [];
    let selectIndex = 0;
    const closeAll = () => {
      instances.forEach((instance) => {
        instance.panel.hidden = true;
        instance.trigger.setAttribute('aria-expanded', 'false');
      });
    };

    document.querySelectorAll('select.ltr-select').forEach((select) => {
      selectIndex += 1;
      const label = select.labels && select.labels.length ? select.labels[0] : select.parentElement.querySelector('label');
      const labelId = label ? (label.id || `custom-select-label-${selectIndex}`) : '';
      if (label && !label.id) label.id = labelId;

      const trigger = document.createElement('button');
      trigger.type = 'button';
      trigger.className = `${select.className} custom-select-trigger`;
      trigger.setAttribute('aria-haspopup', 'listbox');
      trigger.setAttribute('aria-expanded', 'false');
      trigger.setAttribute('aria-controls', `custom-select-options-${selectIndex}`);
      if (labelId) trigger.setAttribute('aria-labelledby', labelId);
      else trigger.setAttribute('aria-label', select.name || 'اختر قيمة');

      const panel = document.createElement('div');
      panel.id = `custom-select-options-${selectIndex}`;
      panel.className = 'custom-select-panel';
      panel.setAttribute('role', 'listbox');
      panel.dir = select.dir || 'ltr';
      panel.hidden = true;

      const options = Array.from(select.options).map((option) => {
        const item = document.createElement('button');
        item.type = 'button';
        item.className = 'custom-select-option';
        item.setAttribute('role', 'option');
        item.textContent = option.textContent;
        item.setAttribute('aria-selected', String(option.selected));
        item.addEventListener('click', () => {
          select.value = option.value;
          select.dispatchEvent(new Event('input', {bubbles: true}));
          select.dispatchEvent(new Event('change', {bubbles: true}));
          closeAll();
          trigger.focus();
        });
        panel.appendChild(item);
        return {source: option, button: item};
      });

      const syncTrigger = () => {
        const selected = options.find((option) => option.source.selected);
        trigger.textContent = selected ? selected.source.textContent : '';
        options.forEach((option) => {
          option.button.setAttribute('aria-selected', String(option.source.selected));
        });
      };
      select.addEventListener('change', syncTrigger);

      const positionPanel = () => {
        const rect = trigger.getBoundingClientRect();
        const viewportWidth = document.documentElement.clientWidth;
        const width = Math.min(rect.width, viewportWidth - 16);
        const left = Math.max(8, Math.min(rect.left, viewportWidth - width - 8));
        const desiredHeight = Math.min(260, options.length * 46 + 12);
        const spaceBelow = window.innerHeight - rect.bottom - 8;
        const openBelow = spaceBelow >= Math.min(desiredHeight, 140);
        const availableHeight = openBelow ? spaceBelow : rect.top - 8;
        const height = Math.min(desiredHeight, Math.max(80, availableHeight));
        panel.style.width = `${width}px`;
        panel.style.left = `${left}px`;
        panel.style.top = `${openBelow ? rect.bottom + 4 : Math.max(8, rect.top - height - 4)}px`;
        panel.style.maxHeight = `${height}px`;
      };

      const openPanel = (focusSelected) => {
        closeAll();
        positionPanel();
        panel.hidden = false;
        trigger.setAttribute('aria-expanded', 'true');
        if (focusSelected) {
          const selected = options.find((option) => option.source.selected);
          const focusTarget = selected ? selected.button : options[0].button;
          if (focusTarget) focusTarget.focus();
        }
      };

      trigger.addEventListener('click', (event) => {
        if (panel.hidden) openPanel(event.detail === 0);
        else closeAll();
      });
      trigger.addEventListener('keydown', (event) => {
        if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
          event.preventDefault();
          openPanel(true);
        }
      });
      panel.addEventListener('keydown', (event) => {
        const optionButtons = options.map((option) => option.button);
        const currentIndex = optionButtons.indexOf(document.activeElement);
        let nextIndex = currentIndex;
        if (event.key === 'ArrowDown') nextIndex = Math.min(currentIndex + 1, optionButtons.length - 1);
        else if (event.key === 'ArrowUp') nextIndex = Math.max(currentIndex - 1, 0);
        else if (event.key === 'Home') nextIndex = 0;
        else if (event.key === 'End') nextIndex = optionButtons.length - 1;
        else if (event.key === 'Escape') {
          closeAll();
          trigger.focus();
          return;
        } else {
          return;
        }
        event.preventDefault();
        optionButtons[nextIndex].focus();
      });

      select.classList.add('custom-select-source');
      select.tabIndex = -1;
      select.setAttribute('aria-hidden', 'true');
      select.insertAdjacentElement('afterend', trigger);
      document.body.appendChild(panel);
      select._customSelectTrigger = trigger;
      instances.push({trigger, panel});
      syncTrigger();
    });
    document.addEventListener('pointerdown', (event) => {
      if (event.target.closest('.custom-select-trigger, .custom-select-panel')) return;
      closeAll();
    });
    window.addEventListener('resize', closeAll);
    window.addEventListener('scroll', (event) => {
      if (instances.some((instance) => instance.panel === event.target)) return;
      closeAll();
    }, true);
  }
  window.addEventListener('DOMContentLoaded', initializeCustomSelects, {once: true});

  function initializeArabicFormValidation() {
    document.querySelectorAll('form [required]').forEach((field) => {
      const labels = field.labels;
      const label = labels && labels.length ? labels[0] : field.parentElement.querySelector('label');
      if (!label || label.querySelector('.required-marker')) return;
      const marker = document.createElement('span');
      marker.className = 'required-marker';
      marker.setAttribute('aria-hidden', 'true');
      marker.textContent = '*';
      label.appendChild(marker);
    });

    function messageFor(field) {
      const validity = field.validity;
      if (validity.valueMissing) return 'هذا الحقل مطلوب.';
      if (validity.typeMismatch) return 'أدخل قيمة بصيغة صحيحة.';
      if (validity.patternMismatch) return 'تحقق من تنسيق القيمة المدخلة.';
      if (validity.rangeUnderflow) return 'القيمة أقل من الحد المسموح.';
      if (validity.rangeOverflow) return 'القيمة أكبر من الحد المسموح.';
      if (validity.stepMismatch || validity.badInput) return 'أدخل قيمة صحيحة.';
      return 'راجع قيمة هذا الحقل.';
    }

    function updateFieldError(field) {
      const visibleField = field._customSelectTrigger || field;
      let feedback = visibleField.nextElementSibling;
      if (field.checkValidity()) {
        field.classList.remove('is-invalid');
        visibleField.classList.remove('is-invalid');
        visibleField.removeAttribute('aria-invalid');
        if (feedback && feedback.classList.contains('field-error')) feedback.remove();
        return true;
      }

      field.classList.add('is-invalid');
      visibleField.classList.add('is-invalid');
      visibleField.setAttribute('aria-invalid', 'true');
      if (!feedback || !feedback.classList.contains('field-error')) {
        feedback = document.createElement('div');
        feedback.className = 'field-error';
        feedback.setAttribute('role', 'alert');
        visibleField.insertAdjacentElement('afterend', feedback);
      }
      feedback.textContent = messageFor(field);
      return false;
    }

    document.querySelectorAll('form').forEach((form) => {
      form.noValidate = true;
      const fields = Array.from(form.elements).filter((field) => field.willValidate);
      fields.forEach((field) => {
        field.addEventListener('input', () => {
          if (field.classList.contains('is-invalid')) updateFieldError(field);
        });
        field.addEventListener('change', () => {
          if (field.classList.contains('is-invalid')) updateFieldError(field);
        });
      });

      form.addEventListener('submit', (event) => {
        const invalidFields = fields.filter((field) => !updateFieldError(field));
        if (invalidFields.length) {
          event.preventDefault();
          const firstInvalid = invalidFields[0]._customSelectTrigger || invalidFields[0];
          firstInvalid.focus();
          firstInvalid.scrollIntoView({behavior: 'smooth', block: 'center'});
        }
      });
    });
  }
  window.addEventListener('DOMContentLoaded', initializeArabicFormValidation, {once: true});
