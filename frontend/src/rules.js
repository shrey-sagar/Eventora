export function canBook(event, now = Date.now()) {
    return event.seats_available > 0 &&
           new Date(event.date_time).getTime() > now;
}

export function canCancel(booking, event, now = Date.now()) {
    return booking.status === "confirmed" &&
           !!event &&
           new Date(event.date_time).getTime() > now;
}

export function money(value) {
    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 2
    }).format(Number(value));
}

export function formatDate(value) {
    return new Date(value).toLocaleString("en-IN", {
        dateStyle: "medium",
        timeStyle: "short"
    });
}

export function localDateTime(value) {
    if (!value) return "";

    const date = new Date(value);
    const local = new Date(
        date.getTime() - date.getTimezoneOffset() * 60000
    );

    return local.toISOString().slice(0, 16);
}
