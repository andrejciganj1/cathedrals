# Do the periods make sense? (2026-12-22)

Owner's question: do the eight periods hold up, or would other categories work better? Made from
`src/world/periods.json`, `src/text/en.js`, the period files in `research/periods/` and a quick web search
(not a research file; nothing here may be shown to players without one). Nothing was changed.

## Recommendation
Keep the eight periods and the two streams. Change how two of them are described, and show each church's
own date. Offer building type and region as a second way to look, not as the main menu.

## Why styles stay the main categories
- They are the names visitors know, and the order shows how one way of building answers another.
- Style labels are modern (`03-romanesque.md` F1, `pre-romanesque.md` F1) and overlap in time. The texts
  already say so, and the branched menu shows it.
- By region: one church per region would lose the development in time, and invites national claims.
- By plan (hall, domed centre, cross): the Romanesque, Gothic and Renaissance churches would share one box.
- By century: breaks where styles overlap (Gothic and Renaissance in the 15th century).

## What does not fit now
1. **Byzantine covers about 900 years with one church of about 1000.** Its two examples, Hagia Sophia and San
   Vitale, are both 6th century, so neither resembles the church the visitor stands in. Byzantine studies
   divide it at 843 and 1204 (Smarthistory's guide, pages by Ousterhout). San Vitale is also in Ravenna, like
   the Early Christian example, so the two periods overlap in place and date (`02-byzantine.md`, Open questions).
2. **Rus' and Muscovy covers 600 years with one 16th-century church.** Its first example, St Sophia in Kyiv,
   is of the 11th century and a different kind of building.
3. **The menu gives the style's span, never the church's own date**, so "6th to 15th centuries" reads as the
   date of the building.
4. **Pre-Romanesque is an umbrella** (Carolingian, Ottonian, early Croatian). It is the only name that holds
   Aachen, Zadar and Hildesheim together: keep it.

## Changes, cheapest first
1. Text only: each church's date in the menu and panel ("this church: about 1000"), in five languages.
2. Text and research: a middle Byzantine example (Hosios Loukas or Nea Moni) beside Hagia Sophia, and the
   Dormition Cathedral in Moscow as an example for Rus' and Muscovy.
3. Later, new churches: an early Byzantine one (Hagia Sophia in 562 is already the candidate for a real
   church) would close the largest hole in the line.
4. Later, a second way in: themes across periods, such as where the altar stands, how the roof is held up,
   where the light comes from.

## What the eight leave out
Protestant churches (built round the pulpit), everything after the 18th century (Neoclassical, Gothic
Revival, modern), wooden churches, Armenia and Georgia, late Gothic. If one is added, a Protestant preaching
church changes the story most: the pulpit takes over from the altar as the focus.
