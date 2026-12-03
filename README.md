# Plant Disease Puzzle

Play it here: https://copyleftcultivars.github.io/plant-disease-puzzle-play/

A puzzle game where you line up short pieces of DNA from microbes that make plants sick. It runs in
a phone browser, in English and Spanish, and needs no account.

This is a test version. We want to find out whether people's solutions can improve on a computer's
alignment. The first time you press Play, the game asks whether to share your solutions. If you say
yes, each puzzle you finish or skip goes to a public dataset,
[CopyleftCultivars/plant-disease-puzzle-solutions](https://huggingface.co/datasets/CopyleftCultivars/plant-disease-puzzle-solutions),
under the Open Database License. Shared rows hold your moves, score, time, language, rule set and a
random code for your browser, and nothing that identifies you. If you say no, nothing leaves your
device. You can change it on the home screen.

The whole game is the one file `index.html`. It is built from a separate repository that isn't
public yet, so please don't edit `index.html` here by hand. The DNA comes from public GenBank
records. The puzzle method follows Borderlands Science (McGill University and partners), and this
project is not affiliated with them.

Made by Copyleft Cultivars, a nonprofit that builds open-source AI tools and data for agriculture
and botany. Code is Apache-2.0 (see `LICENSE`).
