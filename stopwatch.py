import streamlit as st
import streamlit.components.v1 as components

st.title("💣 Countdown Bomb Timer")

components.html(
"""
<div style="text-align:center;font-family:Arial">

    <input id="minutes" type="number" min="0" placeholder="Minutes"
           style="font-size:18px;width:80px;text-align:center">
    <input id="seconds" type="number" min="0" max="59" placeholder="Seconds"
           style="font-size:20px;width:120px;text-align:center"> <!-- Bigger box -->

    <br><br>

    <button onclick="startTimer()">Start</button>
    <button onclick="resetTimer()">Reset</button>

    <h1 id="time">00:00</h1>

    <!-- Bomb -->
    <div id="bomb">
        <div id="fuse"></div>
        <div id="body"></div>
    </div>

    <!-- Flash overlay -->
    <div id="flash"></div>

</div>

<style>
    /* Bomb container */
    #bomb {
        position: relative;
        width: 320px;
        height: 260px;
        margin: 20px auto;
    }

    /* Bomb body */
    #body {
        width: 200px;
        height: 200px;
        background: radial-gradient(circle at 30% 30%, #444, #000);
        border-radius: 50%;
        position: absolute;
        bottom: 0;
        left: 60px;
        box-shadow: inset -10px -10px 20px rgba(0,0,0,0.7);
        transition: all 0.3s ease;
    }

    /* Long fuse */
    #fuse {
        width: 160px;
        height: 8px;
        background: linear-gradient(to left, red, orange, gold);
        position: absolute;
        top: 40px;
        left: 200px;
        border-radius: 4px;
        transform-origin: right center;
    }

    .burning {
        animation: burn linear forwards;
    }

    @keyframes burn {
        from { width: 160px; }
        to   { width: 0px; }
    }

    /* Explosion flash */
    #flash {
        position: absolute;
        top:0; left:0; right:0; bottom:0;
        background: radial-gradient(circle, yellow, transparent 70%);
        opacity: 0;
        pointer-events: none;
        transition: opacity 0.2s ease;
    }

    /* Bomb disintegration */
    .explode {
        animation: disintegrate 0.5s forwards;
    }

    @keyframes disintegrate {
        0% { transform: scale(1) rotate(0deg); opacity: 1; }
        50% { transform: scale(1.2) rotate(15deg); opacity: 0.8; }
        100% { transform: scale(0.1) rotate(60deg); opacity: 0; }
    }
</style>

<script>
    let timer = null;
    let remaining = 0;

    function formatTime(sec) {
        let m = Math.floor(sec / 60);
        let s = sec % 60;
        return String(m).padStart(2,'0') + ":" + String(s).padStart(2,'0');
    }

    function startTimer() {
        if (timer) return;

        let mins = parseInt(document.getElementById("minutes").value) || 0;
        let secs = parseInt(document.getElementById("seconds").value) || 0;

        remaining = mins * 60 + secs;
        if (remaining <= 0) return;

        document.getElementById("time").innerText = formatTime(remaining);

        let fuse = document.getElementById("fuse");
        fuse.className = "burning";
        fuse.style.animationDuration = remaining + "s";

        timer = setInterval(() => {
            remaining--;
            document.getElementById("time").innerText = formatTime(remaining);

            if (remaining <= 0) {
                explode();
            }
        }, 1000);
    }

    function explode() {
        clearInterval(timer);
        timer = null;

        document.getElementById("time").innerText = "💥 BOOM!";
        document.getElementById("fuse").style.display = "none";

        let flash = document.getElementById("flash");
        flash.style.opacity = 1;
        setTimeout(() => { flash.style.opacity = 0; }, 200);

        document.getElementById("body").classList.add("explode");
    }

    function resetTimer() {
        clearInterval(timer);
        timer = null;
        remaining = 0;

        document.getElementById("time").innerText = "00:00";

        let fuse = document.getElementById("fuse");
        fuse.style.display = "block";
        fuse.className = "";

        let body = document.getElementById("body");
        body.className = "";

        document.getElementById("minutes").value = "";
        document.getElementById("seconds").value = "";
    }
</script>
""",
height=520,
)


#python -m streamlit run stopwatch.py