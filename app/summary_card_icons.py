# This file holds the icons used on the summary cards. The icons
# help people recognise what a card is showing before they read
# the figure or label.

from html.parser import HTMLParser
import re
import streamlit as st

CARD_CLASSES = {'stat-card','nr-stat','pa-stat','w-stat','water-stat','wt-stat','w-kpi','water-kpi'}


def kind_for_label(text):
    label = ' '.join(text.lower().split())
    if 'without' in label or 'no recorded' in label:
        return 'unrecorded'
    if 'distance' in label or 'median to' in label:
        return 'distance'
    if 'both' in label or 'connect' in label:
        return 'connections'
    if 'habitat' in label:
        return 'habitat'
    if 'hedgerow' in label:
        return 'hedge'
    if 'tree' in label:
        return 'trees'
    if 'area' in label and ('with project' in label or 'lsoa' in label):
        return 'areas'
    if 'area' in label or 'hectare' in label:
        return 'area'
    if 'project' in label or 'point' in label:
        return 'projects'
    return 'areas'


class Cards(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.source = source
        self.offsets = [0]
        for match in re.finditer('\n', source):
            self.offsets.append(match.end())
        self.stack = []
        self.edits = []

    def handle_starttag(self, tag, attrs):
        if tag != 'div':
            return
        attributes = dict(attrs)
        classes = set(attributes.get('class','').split())
        target = bool(classes & CARD_CLASSES)
        # Recognise the same exact metric-card class convention used by Stage 31.
        target = target or any(re.search(r'(?:^|[-_])(stat|kpi|metric)(?:-card)?$', item) for item in classes)
        line, column = self.getpos()
        self.stack.append({'target':target,'text':[], 'offset':self.offsets[line-1]+column,
                           'tag':self.get_starttag_text(), 'existing':attributes.get('data-card-kind')})

    def handle_data(self, data):
        for entry in self.stack:
            if entry['target']:
                entry['text'].append(data)

    def handle_endtag(self, tag):
        if tag != 'div' or not self.stack:
            return
        entry = self.stack.pop()
        if entry['target']:
            kind = kind_for_label(' '.join(entry['text']))
            opening = re.sub(r'\sdata-card-kind=[\"\'][^\"\']*[\"\']','',entry['tag'])
            opening = opening[:-1] + f' data-card-kind="{kind}">'
            self.edits.append((entry['offset'],len(entry['tag']),opening))


def decorate_cards(source):
    parser = Cards(source)
    parser.feed(source)
    for offset, length, replacement in sorted(parser.edits, reverse=True):
        source = source[:offset] + replacement + source[offset+length:]
    return source


def styled_markdown(body, *args, **kwargs):
    if isinstance(body, str) and '<div' in body:
        body = decorate_cards(body)
    return st.markdown(body, *args, **kwargs)

