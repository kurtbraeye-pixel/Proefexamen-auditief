# Proefexamen-auditief
Oefenquiz rijbewijs B (50 vragen) met voorlezen via Piper (Vlaamse stem "nathalie").

- Werkt als een examen: geen correctie tijdens de quiz. Op het einde de score en geslaagd (vanaf 42/50) of niet, daarna alle vragen nakijken met uitleg. De minimumscore staat als `PASS` in `build.py`.
- Open `index.html` in een browser. Geen internet nodig.
- Vragen aanpassen of toevoegen: bewerk `quiz.json`, zet foto's in `img/` (q51.jpg …) en draai `python3 build.py voices/nl_BE-nathalie-medium.onnx` (nodig: `pip install piper-tts`, ffmpeg, en de stem in `voices/`).
