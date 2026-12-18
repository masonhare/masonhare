[![A spiral galaxy of my GitHub contributions · AI and Full-Stack Software Engineering · Machine Learning and Backend Systems](./galaxy.svg)](https://masonhare.pages.dev/)

<p align="center"><sub>Each bright star in the spiral marks a day I contributed on GitHub. Busier days shine brighter. · December 2026 snapshot</sub></p>

## Hi, I'm Mason

I'm studying computer science at Cal State Northridge and graduating in May 2027. I build AI systems and full-stack applications. My favorite part is figuring out what a program should do when the information it gets is incomplete.

That question came up in [Taskdesk](https://github.com/taskdeskdev/taskdesk) when a model response cut off halfway through a tool call. The agent had received enough text to start acting, but the rest of the instructions were missing. I [changed the agent loop](https://github.com/taskdeskdev/taskdesk/pull/3862) to retry the interrupted response before running the tool.

[![Portfolio](https://img.shields.io/badge/Portfolio-FFCA69?style=for-the-badge&logo=googlechrome&logoColor=151921)](https://masonhare.pages.dev/) [![LinkedIn](https://img.shields.io/badge/LinkedIn-1266B3?style=for-the-badge)](https://www.linkedin.com/in/masonhare/)

<p align="center">
  <img src="https://komarev.com/ghpvc/?username=masonhare&amp;label=Visitors&amp;color=16766b&amp;style=flat" alt="Profile views">
</p>

### What I'm building

**[Sentinel](https://github.com/masonhare/Sentinel) · Network monitoring for Windows** · [Watch the demo](https://www.youtube.com/watch?v=sXkkG8rERyQ)

If a laptop suddenly uploads ten times its usual traffic, where did the data go? My senior project team and I are building Sentinel so IT teams can trace a spike back to a device, compare it with an approved baseline, and see which destinations it contacted.

A Go backend stores traffic history in SQLite. The React and TypeScript dashboard lets an investigator follow a finding back to the underlying traffic and export an audit report.

### Open source

I contribute to [Taskdesk](https://github.com/taskdeskdev/taskdesk), where I work on agent reliability and the controls people use to run their tasks. One bug I investigated involved a queued repair that could restart a job after someone paused it. My fix records why the job stopped so the scheduler can distinguish a manual pause from an automatic one.

#### Recent pull requests

- [Keep manually paused jobs paused during automatic repairs](https://github.com/taskdeskdev/taskdesk/pull/4826)
- [Retry interrupted model responses in the agent loop](https://github.com/taskdeskdev/taskdesk/pull/3862)
- [Keep keyboard focus in the project name field](https://github.com/taskdeskdev/taskdesk/pull/2756)
- [Preserve terminal sign-in links when IPv6 callbacks appear](https://github.com/taskdeskdev/taskdesk/pull/2091)

### Tools I use

**Languages**

<img height="32" src="https://skillicons.dev/icons?i=python,go,ts,js,java,c,cpp,php,html,css" alt="Python, Go, TypeScript, JavaScript, Java, C, C++, PHP, HTML, CSS" title="Python, Go, TypeScript, JavaScript, Java, C, C++, PHP, HTML, CSS"> <img height="32" src="./languages.svg" alt="SQL">

**AI & machine learning**

<img height="32" src="https://skillicons.dev/icons?i=pytorch,tensorflow,opencv" alt="PyTorch, TensorFlow, OpenCV" title="PyTorch, TensorFlow, OpenCV"> <img height="32" src="./ml.svg" alt="Keras, Gymnasium, Optuna, Ray Tune, TensorBoard, Gemini API">

**Web & databases**

<img height="32" src="https://skillicons.dev/icons?i=react,electron,nodejs,express,sqlite,mysql,sequelize" alt="React, Electron, Node.js, Express.js, SQLite, MySQL, Sequelize" title="React, Electron, Node.js, Express.js, SQLite, MySQL, Sequelize"> <img height="32" src="./web.svg" alt="EJS, REST APIs">

**Infrastructure**

<img height="32" src="https://skillicons.dev/icons?i=linux,git,github,docker,aws,nginx" alt="Linux, Git, GitHub, Docker, AWS, NGINX" title="Linux, Git, GitHub, Docker, AWS, NGINX">

**Data, simulation & networking**

<img height="32" src="./data.svg" alt="NumPy, pandas, SUMO, TraCI, Wireshark, Npcap">

### 🔥 My Stats

<p align="center">
  <img src="https://streak-stats.demolab.com/?user=masonhare&amp;theme=dark&amp;background=10161F&amp;ring=FFCA69&amp;fire=FFCA69&amp;currStreakLabel=62DFBF&amp;border=303B47" alt="GitHub contributions, current streak and longest streak">
</p>

### 🐍 GitHub Contribution Snake

![A gold snake follows my public contributions over the past year](./activity.svg)
