# CTE2 Quest Viewer

Web viewer for the Craft to Exile 2 quest book. It shows the FTB Quests chapters like the in-game screen.

> **출처:** 이 저장소는 [Ryongen](https://github.com/Ryongen)님의 [CTE2-Quest-Viewer](https://github.com/Ryongen/CTE2-Quest-Viewer)를 바탕으로 만든 한국어판입니다. 뷰어 본체와 퀘스트 데이터 추출 도구는 원작자의 작업이고, 여기서는 한국어 번역 데이터와 한/EN 전환 기능을 더했습니다.
>
> Based on [CTE2-Quest-Viewer](https://github.com/Ryongen/CTE2-Quest-Viewer) by [Ryongen](https://github.com/Ryongen). This Korean edition adds the Korean translation and a 한/EN toggle.

To update it after a pack update, run `python tools/sync.py --instance "<path to the instance's minecraft folder>"`, then `python tools/build.py`, and push.

The viewer opens in Korean and has a 한/EN button in the top bar. To refresh the Korean text, run `python tools/sync_ko.py --instance "<path to the instance folder>"` after `sync.py` and before `build.py`. It reads the FTB Quest Localizer `ko_kr.json`, the Korean text typed straight into the instance's quest files, and Korean item/mob names from the mods and enabled resource packs.
