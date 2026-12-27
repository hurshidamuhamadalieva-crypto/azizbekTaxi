"""Tarmoqsiz taqqoslash: python benchmark_filter.py"""
import random
import re
import statistics
import timeit

import botTaxi as bot


def main():
    legacy = re.compile('|'.join(re.escape(k) for k in bot.KEYWORDS), re.IGNORECASE)
    rng = random.Random(42)
    samples = [
        'Assalomu alaykum akalar bugun ishlar yaxshimi?',
        'Toshkentdan Rishtonga 2 kishi bor. +998901234567',
        'Тошкентга одам бор. 901234567',
        'Bugun yangi mashina sotiladi, narxi kelishiladi. ' * 20,
        'Salom akalar! ' * 100 + 'pochta bor',
        '🚕 ' * 500 + 'mashina kerak',
        'Mashinada ayol kishi bor. 2 ta odam kam',
        'Шу ерга кетади',
        'Toshkentga 1ta kamlarga odam bor',
        'Фарғона Тошкент. Аёл бор, 2та кам',
        "Diyor, yozish uchun guruhga 5 ta odam qo‘shing. Qo‘shdingiz 0/5",
        'Toshkentga 5 ta odam bor. 901234567',
    ]
    corpus = rng.choices(samples, weights=[15, 15, 10, 10, 5, 5, 10, 5, 5, 10, 5, 5], k=1000)
    assert all(bool(legacy.search(text)) == bot.matches_keywords(text) for text in corpus)
    old = statistics.median(timeit.repeat(lambda: [bool(legacy.search(t)) for t in corpus], number=1, repeat=5))
    new = statistics.median(timeit.repeat(lambda: [bot.matches_keywords(t) for t in corpus], number=1, repeat=5))
    # Takroriy namunalar keshsiz ishlash vaqtini yashirmasin.
    classify = bot.is_customer_request.__wrapped__
    context = statistics.median(timeit.repeat(
        lambda: [classify(t) for t in corpus], number=1, repeat=5,
    ))
    repeated = statistics.median(timeit.repeat(
        lambda: [bot.is_customer_request(t) for t in corpus], number=1, repeat=5,
    ))
    print(f'Corpus: {len(corpus)} messages; {len(bot.KEYWORDS)} keywords; median of 5 runs')
    print(f'Original keywords: {old * 1000:.2f} ms ({len(corpus) / old:,.0f} messages/s)')
    print(f'Keyword trie:      {new * 1000:.2f} ms ({len(corpus) / new:,.0f} messages/s)')
    print(f'Context filter:    {context * 1000:.2f} ms ({len(corpus) / context:,.0f} messages/s)')
    print(f'Repeated messages: {repeated * 1000:.2f} ms ({len(corpus) / repeated:,.0f} messages/s)')
    print(f'Keyword lookup speedup: {old / new:.2f}x (Telegram network excluded)')


if __name__ == '__main__':
    main()
