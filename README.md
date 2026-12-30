[![My GitHub contribution calendar turns into a spiral galaxy · AI and Full-Stack Software Engineering · Machine Learning and Backend Systems](https://cdn.jsdelivr.net/gh/masonhare/masonhare@d4bdf9aced77739f0609e3afc6eaa8f677b25f3f/vortex.svg)](https://raw.githubusercontent.com/masonhare/masonhare/d4bdf9aced77739f0609e3afc6eaa8f677b25f3f/atlas.svg "Open the galaxy to hover or tap a day")

<p align="center">
  <a href="https://masonhare.pages.dev/"><img src="https://cdn.jsdelivr.net/gh/masonhare/masonhare@main/portfolio.svg" alt="Portfolio" height="32"></a>&nbsp;&nbsp;
  <a href="https://www.linkedin.com/in/masonhare/"><img src="https://cdn.jsdelivr.net/gh/masonhare/masonhare@main/linkedin.svg" alt="LinkedIn" height="32"></a>&nbsp;&nbsp;
  <img src="https://komarev.com/ghpvc/?username=masonhare&amp;label=Visitors&amp;color=087E85&amp;style=for-the-badge" height="32" alt="Visitors">
</p>

## Hi, I'm Mason Hare

I study computer science at California State University, Northridge, and graduate in May 2027. I build full-stack applications and train reinforcement learning agents. Lately I've been working on two questions. When should a traffic light change? And when does a change in network traffic deserve a closer look?

### [StopGuardian](https://github.com/masonhare/StopGuardian) · Adaptive traffic signals

[![Illustration of a four-way intersection. Rainbow DQN uses queues and the current light to decide whether to hold or advance the signal.](https://cdn.jsdelivr.net/gh/masonhare/masonhare@main/intersection.svg)](https://github.com/masonhare/StopGuardian#demo)

I trained a Rainbow DQN agent in PyTorch, ran **150 tuning trials** and analyzed **over 200,000 interactions**. In my SUMO simulations, queues averaged 40–45 vehicles with fixed timers. With the agent, typical averages ranged from 25 vehicles to the low 30s.

[Run the demo](https://github.com/masonhare/StopGuardian#demo) · [Compare queue lengths](https://github.com/masonhare/StopGuardian/tree/main/results/demo/combined) · [See the model architecture](https://github.com/masonhare/StopGuardian#rainbow-dqn-architecture)

### Sentinel · Network monitoring for Windows

My senior project team and I are building Sentinel so IT teams can investigate unusual traffic. A technician can open a finding, compare a device's activity with its own history and trace the change back to the underlying records.

I built the Go REST APIs and the React and TypeScript dashboard that connect findings to traffic records in SQLite. I also integrated Gemini to explain flagged activity using the same evidence a technician can review and export. [Watch the demo](https://www.youtube.com/watch?v=sXkkG8rERyQ)

### Open source · [Dreamshift](https://github.com/dreamshiftdev/dreamshift)

Two of my [merged fixes](https://github.com/dreamshiftdev/dreamshift/pulls?q=is%3Apr+is%3Amerged+author%3Amasonhare) for this self-hosted AI assistant address what happens when a task gets interrupted.

- **[Scheduled jobs](https://github.com/dreamshiftdev/dreamshift/pull/4826)** · A queued repair now respects a manual pause. Jobs paused automatically after repeated failures can still recover.
- **[Agent responses](https://github.com/dreamshiftdev/dreamshift/pull/3862)** · The agent retries interrupted responses before it saves partial text or executes an incomplete tool call.

## GitHub activity

<p align="center">
  <img src="https://cdn.jsdelivr.net/gh/masonhare/masonhare@d4bdf9aced77739f0609e3afc6eaa8f677b25f3f/streak.svg" alt="Contributions this year and all time, current streak and longest streak">
</p>

<p align="center">
  <img src="https://cdn.jsdelivr.net/gh/masonhare/masonhare@d4bdf9aced77739f0609e3afc6eaa8f677b25f3f/radar.svg" width="405" alt="Activity radar showing commits, pull requests, reviews, issues, stars earned and public repositories">
  <img src="https://cdn.jsdelivr.net/gh/masonhare/masonhare@d4bdf9aced77739f0609e3afc6eaa8f677b25f3f/code.svg" width="405" alt="Share of source lines I added by language across public and private GitHub projects">
</p>

![Weekly contributions by calendar year and daily activity over the last 365 days](https://cdn.jsdelivr.net/gh/masonhare/masonhare@d4bdf9aced77739f0609e3afc6eaa8f677b25f3f/history.svg)

<details>
<summary>How I calculate these charts</summary>

- The galaxy and snake show the current calendar year. Open the galaxy to explore individual days.
- The history chart totals each year separately. The lower grid covers the last 365 days. Larger, warmer dots mean more activity.
- The streaks count consecutive days across year boundaries. Today's streak stays active through the end of the day in Pacific time.
- The radar uses a logarithmic scale. It combines public contribution categories with current public repository and star counts. Calendar totals also include anonymized private contributions.
- Languages show each language’s share of the source lines I added in public and private repositories. I count each commit once across pushed branches and forks, even when a project has several copies. Later edits can count again. I skip merges, binaries, dependencies and common generated files. The date shows the last successful scan.

[View the chart generator](./.github/insights.py) · [How I count code](./.github/languages.md) · [See the latest refresh](https://github.com/masonhare/masonhare/actions/workflows/calendar.yml)

</details>

### Tools I use

**Languages**

<img height="32" src="https://skillicons.dev/icons?i=python,go,ts,js,java,c,cpp,php,html,css" alt="Python, Go, TypeScript, JavaScript, Java, C, C++, PHP, HTML, CSS" title="Python, Go, TypeScript, JavaScript, Java, C, C++, PHP, HTML, CSS"> <img height="32" src="https://cdn.jsdelivr.net/gh/masonhare/masonhare@main/languages.svg" alt="SQL">

**AI & machine learning**

<img height="32" src="https://skillicons.dev/icons?i=pytorch,tensorflow,opencv" alt="PyTorch, TensorFlow, OpenCV" title="PyTorch, TensorFlow, OpenCV"> <img height="32" src="https://cdn.jsdelivr.net/gh/masonhare/masonhare@main/ml.svg" alt="Keras, Gymnasium, Optuna, Ray Tune, TensorBoard, Gemini API">

**Web & databases**

<img height="32" src="https://skillicons.dev/icons?i=react,electron,nodejs,express,sqlite,mysql,sequelize" alt="React, Electron, Node.js, Express.js, SQLite, MySQL, Sequelize" title="React, Electron, Node.js, Express.js, SQLite, MySQL, Sequelize"> <img height="32" src="https://cdn.jsdelivr.net/gh/masonhare/masonhare@main/web.svg" alt="EJS, REST APIs">

**Infrastructure**

<img height="32" src="https://skillicons.dev/icons?i=linux,git,github,docker,aws,nginx" alt="Linux, Git, GitHub, Docker, AWS, NGINX" title="Linux, Git, GitHub, Docker, AWS, NGINX">

**Data, simulation & networking**

<img height="32" src="https://cdn.jsdelivr.net/gh/masonhare/masonhare@main/data.svg" alt="NumPy, pandas, SUMO, TraCI, Wireshark, Npcap">

### Contribution snake

![Three snakes follow my GitHub contributions this calendar year](https://cdn.jsdelivr.net/gh/masonhare/masonhare@d4bdf9aced77739f0609e3afc6eaa8f677b25f3f/activity.svg)
