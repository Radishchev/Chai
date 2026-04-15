let board = null
let game = new Chess()


function populateRatings() {

    const select = document.getElementById("rating")

    for (let r = 700; r <= 3100; r += 100) {

        const option = document.createElement("option")

        option.value = r
        option.text = r

        if (r === 1600) option.selected = true

        select.appendChild(option)
    }
}


function startGame() {

    const rating = parseInt(document.getElementById("rating").value)

    fetch("/start", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({rating: rating})
    })
    .then(r => r.json())
    .then(data => {

        game.load(data.board)

        board.position(data.board)

        document.getElementById("botInfo").innerHTML = "Waiting for bot..."

        updateStats()
    })
}


function onDrop(source, target) {

    let move = game.move({
        from: source,
        to: target,
        promotion: "q"
    })

    if (move === null) return "snapback"

    let uci = move.from + move.to

    if (move.promotion) uci += move.promotion

    fetch("/move", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({move: uci})
    })
    .then(r => r.json())
    .then(data => {

        game.load(data.board)

        board.position(data.board)

        updateStats()

        if (data.status === "game_over") {
            document.getElementById("botInfo").innerHTML =
                `<b>Game over:</b> ${data.result}`
            return
        }

        updateBotInfo(data.bot_info)
    })
}


function updateStats() {

    fetch("/stats")
        .then(r => r.json())
        .then(data => {

            if (!data || data.length === 0) {
                document.getElementById("moveStats").innerHTML =
                    "<i>No data for this position</i>"
                return
            }

            let html = ""

            data.forEach(m => {
                html += `
                <div style="margin-bottom: 6px; padding: 4px; border-bottom: 1px solid #ddd;">
                    <b>${m.move}</b> &nbsp;|&nbsp;
                    Games: ${m.count} &nbsp;|&nbsp;
                    Win rate: ${m.winrate}% &nbsp;|&nbsp;
                    Typical time: ${m.typical_time}
                </div>
                `
            })

            document.getElementById("moveStats").innerHTML = html
        })
}


function updateBotInfo(info) {

    if (!info) return

    let candidatesHtml = ""

    if (info.candidates && info.candidates.length > 0) {

        candidatesHtml = `
        <br>
        <b>Could have played:</b>
        <ul style="margin: 4px 0; padding-left: 18px;">
        `

        info.candidates.forEach(c => {
            candidatesHtml += `
            <li>
                <b>${c.move}</b> —
                ${c.count} games,
                ${c.winrate}% WR,
                typical time: ${c.typical_time}
            </li>
            `
        })

        candidatesHtml += "</ul>"
    }

    document.getElementById("botInfo").innerHTML = `
        <b>Played:</b> ${info.move}<br>
        <b>Games in DB:</b> ${info.games}<br>
        <b>Win rate:</b> ${info.winrate}%<br>
        <b>Typical time:</b> ${info.typical_time}<br>
        <b>Think time (simulated):</b> ${info.delay}s
        ${candidatesHtml}
    `
}


window.onload = () => {

    populateRatings()

    board = Chessboard("board", {
        draggable: true,
        position: "start",
        onDrop: onDrop,
        pieceTheme:
        "https://chessboardjs.com/img/chesspieces/wikipedia/{piece}.png"
    })
}

