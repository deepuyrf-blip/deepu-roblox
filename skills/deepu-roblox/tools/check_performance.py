"""Check measurements from tracked crops; see prevention.md."""
import json
import math
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(x):
    require(type(x) in (int, float) and math.isfinite(x) and x >= 0, 'Invalid measurement')
    return x


def check(data):
    require(isinstance(data, dict) and data and set(data) <= {'blinks','closures','ink'},
            'Expected blinks, closures or ink')
    for key in ('blinks','closures'):
        if key in data:
            require(isinstance(data[key], list) and data[key], 'Empty '+key)
    for i, blink in enumerate(data.get('blinks', [])):
        rows, c = blink['eyes'], blink['closed']
        require(all(len(row) == 2 for row in rows) and type(c) is int and
                2 <= c <= len(rows)-3, 'Include both eyes and partial frames')
        for side, samples in enumerate(zip(*rows)):
            values = [number(v) for v in samples]
            label = f'Blink {i+1}, eye {side+1}'
            require(values.index(0) == c if 0 in values else False, label+': closure timing')
            end = len(values)-1-values[::-1].index(0)
            require(end <= len(values)-3 and not any(values[c:end+1]), label+': interrupted blink')
            for part in (values[:c+1], values[end:][::-1]):
                require(part == sorted(part, reverse=True) and part[0] > part[-2] > 0,
                        label+': inspect intermediate frames')
    for i, (gap, vowel) in enumerate(data.get('closures', [])):
        require(number(gap) < number(vowel), f'Inspect speech pair {i+1}')
    if 'ink' in data:
        ink = data['ink']
        low, high = number(ink['hidden_max']), number(ink['visible_min'])
        require(low < high and min(number(ink[k]) for k in ('before','after')) >= high,
                'Missing reveal or invalid thresholds')
        require(isinstance(ink['hidden'], list) and ink['hidden'], 'Missing concealment')
        for i, count in enumerate(ink['hidden']):
            require(number(count) <= low, f'Ink visible at hidden sample {i+1}')


if __name__ == '__main__':
    with open(sys.argv[1], encoding='utf8') as f:
        check(json.load(f))
    print('Supplied measurements passed. Visual and listening review still required.')
