"""Create a year of distinct artwork briefs from the app's seven study books."""
import datetime as dt
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LESSONS = ROOT / 'data/bible-year/lessons.json'
CALENDAR = ROOT / 'data/bible-year/calendar.json'
OUTPUT = ROOT / 'data/bible-daily-art/manifest.json'
PREVIOUS = ROOT / 'data/bible-instagram/manifest-v2.json'
START = dt.date(2027, 1, 1)
STYLES = (
    'luminous watercolor with soft paper grain',
    'hand-cut layered paper illustration',
    'stained glass with jewel colors and lead lines',
    'gold foil Art Deco poster illustration',
    'quiet editorial photography with natural light',
    'woodcut print with expressive carved marks',
    'ink wash landscape with delicate brushwork',
    'ornate Byzantine-inspired mosaic',
    'oil painting with warm impasto texture',
    'minimal ceramic relief and soft shadows',
    'vintage screen print with restrained colors',
    'pastel chalk illustration on textured paper',
    'illuminated manuscript with floral borders',
    'contemporary geometric illustration',
    'cyanotype with white botanical details',
    'soft three-dimensional storybook illustration',
    'embroidered textile art with visible thread',
    'monochrome charcoal drawing with one gold accent',
    'hand-painted folk art with bold pattern',
    'cinematic miniature diorama photography',
    'modern linocut with generous negative space',
    'serene Japanese-style woodblock landscape',
    'colored pencil illustration on cream paper',
    'warm sepia photographic collage',
)
EDITORIAL_QUOTES = {
    1: 'You can bear fruit in every season of life.',
    3: "Your worth is held in God's love.",
    6: 'Love builds a new home without forgetting the people who raised us.',
    12: 'Trusting God frees us from carrying every burden alone.',
    13: 'A patient answer can make room for grace in a difficult conversation.',
    16: 'You were made with care and wonder.',
    19: 'Humility grows when we put others before ourselves.',
    20: 'A common purpose grows when we lay down our own agendas.',
    21: 'God invites us into a relationship of trust and gratitude.',
    25: 'Every worry can become a conversation with God.',
    34: 'Serving one another is a joyful response to love.',
    36: 'Gratitude helps us see God’s gifts in ordinary days.',
    37: 'Sometimes God answers with a quiet thought or a kind word.',
    38: 'Integrity chooses the right path, even when shortcuts look easy.',
    39: 'Celebrate a friend’s victory as warmly as your own.',
    40: 'Your work matters, but it is not the whole of who you are.',
    41: 'God welcomes the quiet conversation no one else hears.',
    47: 'Spiritual leadership starts with listening and serving.',
    51: 'Gratitude notices the good in every day.',
    54: 'Faithful brotherhood stays present when life gets hard.',
    55: 'Faithfulness with little things teaches the heart to trust God with more.',
    58: 'Love travels farther when we share it with someone new.',
    59: 'God welcomes the anxious heart and offers a steadier hope.',
    61: 'When fear rises, faith can still take the next step.',
    62: 'Different gifts can serve one purpose when we walk together in Christ.',
    63: 'Jesus meets us in ordinary moments and makes room for wonder.',
    64: 'Christ’s light can comfort us in every season of life.',
    66: 'Let your choices reflect what you believe.',
    69: 'Grace listens with humility before it answers.',
    70: 'Jesus sends us out with a promise: we never go alone.',
    71: 'The heart behind a gift matters more than its size.',
    72: 'Courage can take a step even while feeling afraid.',
    73: 'The blessed life begins with mercy, humility, and a hunger for what is right.',
    76: 'Patience gives love room to grow on God’s timetable.',
    78: 'An eternal hope changes how we spend this ordinary day.',
    80: 'A renewed mind notices paths that fear could never see.',
    86: 'Wonder can find us at breakfast, after school, or beneath a rainbow.',
    90: 'A shared vision grows stronger when both hearts choose the same direction.',
    100: 'Knowing you belong to Christ can make kindness feel natural.',
    122: 'Generosity can be time, talent, or simply a listening ear.',
    171: 'Joy grows when we thank God for our own path instead of comparing it.',
    186: 'Trust that God is at work even when life feels chaotic.',
    233: 'A smile, a helping hand, and gratitude can brighten the day.',
    328: 'Faithful care makes room for planning, serving, and gratitude.',
}


def main():
    lessons = json.loads(LESSONS.read_text(encoding='utf-8'))
    calendar = json.loads(CALENDAR.read_text(encoding='utf-8'))
    previous = {row['quote'].casefold() for row in json.loads(PREVIOUS.read_text(encoding='utf-8'))}
    by_key = {(row['book_id'].removeprefix('52-week-bible-study-for-'), row['week_number']): row
              for row in lessons}
    seen = set()
    posts = []
    for index, entry in enumerate(calendar, 1):
        lesson = by_key.get((entry['book'], entry['week']))
        takeaway = next((part['body'].strip() for part in lesson['sections']
                         if part['type'] == 'key_takeaway'), '') if lesson else ''
        opening = next((part['body'].strip() for part in lesson['sections']
                        if part['type'] == 'opening_story'), '') if lesson else ''
        reflection = next((part['text'].strip() for part in entry['short']
                           if part['title'] == 'REFLECT'), '')
        meaning = next((part['body'].strip() for part in lesson['sections']
                        if part['type'] == 'what_it_means'), '') if lesson else ''
        alternatives = [sentence.strip() for sentence in re.split(r'(?<=[.!?])\s+', meaning)
                        if 35 <= len(sentence.strip()) <= 120]
        candidates = (takeaway, reflection, *alternatives)
        candidates = sorted(candidates, key=lambda candidate: len(candidate) > 95)
        quote = next((candidate for candidate in candidates
                      if candidate and candidate.casefold() not in seen
                      and candidate.casefold() not in previous), None)
        quote = EDITORIAL_QUOTES.get(index, quote)
        if quote is None:
            quote = f"God is still writing a good chapter in our {entry['title'].lower()} journey."
        if quote.casefold() in seen:
            quote = f"{quote} Today, take one faithful step."
        seen.add(quote.casefold())
        date = START + dt.timedelta(days=index - 1)
        posts.append({
            'id': index,
            'date': date.isoformat(),
            'file': f'{index:03}.jpg',
            'book': entry['book'],
            'week': entry['week'],
            'title': entry['title'],
            'scripture': entry['scripture'],
            'quote': quote,
            'style': STYLES[(index - 1) % len(STYLES)],
            'scene': opening[:260] if opening else entry['title'],
            'caption': (f"{quote}\n\nRead {entry['scripture']} and reflect today. "
                        'Explore more studies in our app—link in bio.\n\n'
                        '#Jesus #Bible #BibleStudy #DailyDevotional #ChristianFaith #Prayer #Scripture'),
        })
    assert len(posts) == 365 and len(seen) == 365
    assert posts[-1]['date'] == '2027-12-31'
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(posts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Wrote {len(posts)} unique artwork briefs: {posts[0]["date"]} through {posts[-1]["date"]}')


if __name__ == '__main__':
    main()
