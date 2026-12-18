const result = document.querySelector('#result');
const expression = document.querySelector('#expression');
const keypad = document.querySelector('.keypad');

let displayValue = '0';
let storedValue = null;
let pendingOperator = null;
let waitingForOperand = false;
let lastOperand = null;
let lastOperator = null;
let justEvaluated = false;

const operators = {
  add: (left, right) => left + right,
  subtract: (left, right) => left - right,
  multiply: (left, right) => left * right,
  divide: (left, right) => left / right,
};
const symbols = { add: '+', subtract: '−', multiply: '×', divide: '÷' };

function format(value) {
  if (!Number.isFinite(value)) return 'Error';
  if (Object.is(value, -0)) value = 0;
  const rounded = Number.parseFloat(value.toPrecision(12));
  const text = String(rounded);
  return text.length > 14 ? rounded.toExponential(7) : text;
}

function render() {
  result.textContent = displayValue;
}

function showError() {
  displayValue = 'Error';
  storedValue = null;
  pendingOperator = null;
  waitingForOperand = true;
  lastOperand = null;
  lastOperator = null;
  justEvaluated = false;
  expression.textContent = 'Cannot divide by zero';
  render();
}

function inputDigit(digit) {
  if (displayValue === 'Error' || waitingForOperand || justEvaluated) {
    displayValue = digit;
    waitingForOperand = false;
    if (justEvaluated) {
      storedValue = null;
      pendingOperator = null;
      expression.textContent = '\u00a0';
    }
    justEvaluated = false;
  } else if (displayValue.replace('-', '').replace('.', '').length < 12) {
    displayValue = displayValue === '0' ? digit : displayValue + digit;
  }
  render();
}

function inputDecimal() {
  if (displayValue === 'Error' || waitingForOperand || justEvaluated) {
    displayValue = '0.';
    waitingForOperand = false;
    if (justEvaluated) {
      storedValue = null;
      pendingOperator = null;
      expression.textContent = '\u00a0';
    }
    justEvaluated = false;
  } else if (!displayValue.includes('.')) {
    displayValue += '.';
  }
  render();
}

function calculate(left, right, operator) {
  return operators[operator](left, right);
}

function chooseOperator(operator) {
  if (displayValue === 'Error') return;
  const current = Number(displayValue);
  if (pendingOperator && !waitingForOperand) {
    const value = calculate(storedValue, current, pendingOperator);
    if (!Number.isFinite(value)) return showError();
    displayValue = format(value);
    storedValue = value;
    render();
  } else {
    storedValue = current;
  }
  pendingOperator = operator;
  waitingForOperand = true;
  justEvaluated = false;
  expression.textContent = `${format(storedValue)} ${symbols[operator]}`;
}

function equals() {
  if (displayValue === 'Error') return;
  const operator = pendingOperator || lastOperator;
  const right = pendingOperator
    ? (waitingForOperand ? storedValue : Number(displayValue))
    : lastOperand;
  if (!operator || right === null) return;
  const left = pendingOperator ? storedValue : Number(displayValue);
  const value = calculate(left, right, operator);
  if (!Number.isFinite(value)) return showError();
  expression.textContent = `${format(left)} ${symbols[operator]} ${format(right)} =`;
  displayValue = format(value);
  lastOperator = operator;
  lastOperand = right;
  storedValue = null;
  pendingOperator = null;
  waitingForOperand = true;
  justEvaluated = true;
  render();
}

function activate(key) {
  if (/^\d$/.test(key)) return inputDigit(key);
  if (key === 'decimal') return inputDecimal();
  if (key in operators) return chooseOperator(key);
  if (key === 'equals') return equals();
  if (key === 'clear') {
    displayValue = '0';
    storedValue = null;
    pendingOperator = null;
    waitingForOperand = false;
    lastOperand = null;
    lastOperator = null;
    justEvaluated = false;
    expression.textContent = '\u00a0';
    return render();
  }
  if (displayValue === 'Error') return;
  if (key === 'sign') {
    if (Number(displayValue) !== 0) displayValue = displayValue.startsWith('-') ? displayValue.slice(1) : `-${displayValue}`;
  } else if (key === 'percent') {
    displayValue = format(Number(displayValue) / 100);
  } else if (key === 'backspace' && !waitingForOperand && !justEvaluated) {
    displayValue = displayValue.length > 1 ? displayValue.slice(0, -1) : '0';
    if (displayValue === '-') displayValue = '0';
  }
  render();
}

keypad.addEventListener('click', (event) => {
  const button = event.target.closest('button[data-key]');
  if (button) activate(button.dataset.key);
});

document.addEventListener('keydown', (event) => {
  if (event.altKey || event.ctrlKey || event.metaKey) return;
  const key = event.key;
  if (/^\d$/.test(key)) activate(key);
  else if (key === '.') activate('decimal');
  else if (key === '+') activate('add');
  else if (key === '-') activate('subtract');
  else if (key === '*') activate('multiply');
  else if (key === '/') { event.preventDefault(); activate('divide'); }
  else if (key === 'Enter' || key === '=') { event.preventDefault(); activate('equals'); }
  else if (key === 'Escape') activate('clear');
  else if (key === 'Backspace') activate('backspace');
  else if (key === '%') activate('percent');
});

render();
