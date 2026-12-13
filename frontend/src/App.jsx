// eventora-brand-logo-v1
import eventoraLogo from "./assets/eventora-brand.png";
﻿import React, { useState, useEffect } from "react";
import { api } from "./api.js";
import { canBook, canCancel, money, formatDate, localDateTime } from "./rules.js";

// eventora-premium-ui
function TicketPurchase({ event, now, busy, onBook }) {
    const [quantity, setQuantity] = useState("1");
    const count = Number(quantity);
    const available = canBook(event, now);
    const valid = Number.isInteger(count) && count > 0 && count <= event.seats_available;
    return (
        <form className="ticket-purchase" onSubmit={onBook}>
            <div className="purchase-line">
                <label>Tickets
                    <input name="tickets" type="number" min="1" step="1"
                        max={Math.max(1, event.seats_available)} value={quantity}
                        onChange={e => setQuantity(e.target.value)} required
                        disabled={busy || !available}/>
                </label>
                <div className="purchase-total" aria-live="polite">
                    <span>Total</span>
                    <strong>{available && valid ? money(count * Number(event.ticket_price)) : "—"}</strong>
                </div>
            </div>
            <button className="primary book-cta" disabled={busy || !available || !valid}>
                {available ? "Book tickets →" : "Unavailable"}
            </button>
        </form>
    );
}

export default function App() {
    const [session, setSession] = useState(null);
    const [register, setRegister] = useState(false);
    const [page, setPage] = useState("events");
    const [events, setEvents] = useState([]);
    const [bookings, setBookings] = useState([]);
    const [editing, setEditing] = useState(null);
    const [message, setMessage] = useState("");
    const [error, setError] = useState("");
    const [busy, setBusy] = useState(false);
    const [now, setNow] = useState(Date.now());

    useEffect(() => {
        const timer = setInterval(() => setNow(Date.now()), 1000);
        return () => clearInterval(timer);
    }, []);

    function logout() {
        setSession(null);
        setEvents([]);
        setBookings([]);
        setEditing(null);
        setPage("events");
        setMessage("");
        setError("");
    }

    async function run(action) {
        setBusy(true);
        setError("");
        setMessage("");

        try {
            await action();
            return true;
        } catch (err) {
            if (err.status === 401 && session) logout();
            setError(err.message);
            return false;
        } finally {
            setBusy(false);
        }
    }

    function request(path, method = "GET", body) {
        return api(path, {
            method,
            ...(body === undefined ? {} : {
                body: JSON.stringify(body)
            })
        }, session.token);
    }

    async function refresh() {
        setEvents(await request("/events"));
        setBookings(await request("/bookings/me"));
    }

    function authenticate(e) {
        e.preventDefault();
        const data = Object.fromEntries(new FormData(e.currentTarget));

        run(async () => {
            if (register) {
                await api("/auth/register", {
                    method: "POST",
                    body: JSON.stringify(data)
                });
            }

            const result = await api("/auth/login", {
                method: "POST",
                body: JSON.stringify({
                    email: data.email,
                    password: data.password
                })
            });

            const token = result.access_token;
            const user = await api("/auth/me", {}, token);
            const list = await api("/events", {}, token);
            const history = await api("/bookings/me", {}, token);

            setSession({ user, token });
            setEvents(list);
            setBookings(history);
            setPage("events");
            setMessage("Welcome, " + user.name);
        });
    }

    function navigate(destination) {
        run(async () => {
            await refresh();
            setEditing(null);
            setPage(destination);
        });
    }

    function search(e) {
        e.preventDefault();
        const data = Object.fromEntries(new FormData(e.currentTarget));

        if (data.date_from) {
            data.date_from = new Date(
                data.date_from + "T00:00:00"
            ).toISOString();
        }

        if (data.date_to) {
            data.date_to = new Date(
                data.date_to + "T23:59:59.999"
            ).toISOString();
        }

        const query = new URLSearchParams(
            Object.entries(data).filter(([, v]) => v !== "")
        );

        run(async () => {
            setEvents(await request("/events/search?" + query));
        });
    }

    function book(e, id) {
        e.preventDefault();
        const tickets = Number(
            new FormData(e.currentTarget).get("tickets")
        );

        run(async () => {
            const result = await request(
                `/events/${id}/book`, "POST", { tickets }
            );

            await refresh();
            setMessage("Booking confirmed! Total: " +
                money(result.total_price));
        });
    }

    function cancel(id) {
        if (!window.confirm("Cancel this booking?")) return;

        run(async () => {
            await request(`/bookings/${id}/cancel`, "POST");
            await refresh();
            setMessage("Booking cancelled. Seats restored.");
        });
    }

    function saveEvent(e) {
        e.preventDefault();
        const form = e.currentTarget;
        const data = Object.fromEntries(new FormData(form));

        data.date_time = new Date(data.date_time).toISOString();

        if (!editing) {
            data.seats_available = Number(data.seats_available);
        }

        run(async () => {
            await request(
                editing ? `/events/${editing.id}` : "/events",
                editing ? "PUT" : "POST",
                data
            );

            await refresh();
            setMessage(editing ? "Event updated." : "Event created.");
            form.reset();
            setEditing(null);
        });
    }

    function deleteEvent(id) {
        if (!window.confirm("Delete this event?")) return;

        run(async () => {
            await request(`/events/${id}`, "DELETE");
            await refresh();
            setMessage("Event deleted.");
        });
    }

    function addSeats(e, id) {
        e.preventDefault();
        const seats = Number(
            new FormData(e.currentTarget).get("seats")
        );

        run(async () => {
            await request(
                `/events/${id}/add-seats`, "POST", { seats }
            );
            await refresh();
            setMessage("Seats added successfully.");
        });
    }

    return (
        <>
            <header className="navbar">
                <div className="brand eventora-brand"><img className="eventora-logo" src={eventoraLogo} alt="Eventora" width="390" height="110" decoding="async" /></div>

                {session && (
                    <nav>
                        <button className={page === "events" ? "nav-active" : ""} aria-current={page === "events" ? "page" : undefined} disabled={busy} onClick={() => navigate("events")}>
                            Explore
                        </button>

                        <button className={page === "bookings" ? "nav-active" : ""} aria-current={page === "bookings" ? "page" : undefined} disabled={busy} onClick={() => navigate("bookings")}>
                            My Bookings
                        </button>

                        {session.user.role === "admin" && (
                            <button className={page === "admin" ? "nav-active" : ""} aria-current={page === "admin" ? "page" : undefined} disabled={busy} onClick={() => navigate("admin")}>
                                Admin Dashboard
                            </button>
                        )}

                        <button className="secondary" disabled={busy}
                            onClick={logout}>Logout</button>
                    </nav>
                )}
            </header>

            <main>
                {message && <div className="notice" role="status">
                    {message}
                </div>}

                {error && <div className="error" role="alert">
                    {error}
                </div>}

                {!session ? (
                    <section className="auth-layout">
                        <div>
                            <span className="eyebrow">
                                YOUR NEXT EXPERIENCE AWAITS
                            </span>
                            <h1>Discover.<br/>Book.<br/>Experience.</h1>
                            <p className="muted">
                                Discover extraordinary events and create
                                unforgettable memories with Eventora.
                            </p>
                        </div>

                        <form className="panel auth-panel space-y-4" onSubmit={authenticate}>

                            <h2>{register ? "Create account" :
                                "Welcome back"}</h2>

                            {register && (
                                <label>Full name
                                    <input name="name" required minLength="2"/>
                                </label>
                            )}

                            <label>Email
                                <input name="email" type="email" required/>
                            </label>

                            <label>Password
                                <input name="password" type="password"
                                    required minLength={register ? 8 : undefined}/>
                            </label>

                            <button className="primary w-full" disabled={busy}>
                                {busy ? "Please wait..." :
                                    register ? "Register" : "Sign in"}
                            </button>

                            <button type="button" className="secondary w-full"
                                disabled={busy}
                                onClick={() => setRegister(!register)}>
                                {register ? "Already registered? Login" :
                                    "New user? Create account"}
                            </button>
                        </form>
                    </section>
                ) : (
                    <>
                        {page === "events" && (
                            <section className="space-y-6">
                                <div className="hero">
    <div className="hero-copy">
        <span className="eyebrow">THE GOOD TIMES START HERE</span>
        <h1>Go out.<br/>Make memories<span className="hero-dot">.</span></h1>
        <p>Concerts, sports, workshops and more. Find your next experience, {session.user.name}.</p>
        <a className="hero-link" href="#discover-events">Explore events ↓</a>
    </div>
    <div className="hero-ticket" aria-hidden="true">
        <div className="ticket-top">EVENTORA <span>✦</span></div>
        <div className="ticket-title">Your next<br/>great story.</div>
        <div className="ticket-bottom"><span>ADMIT ONE<br/>LIVE EXPERIENCES</span><span className="barcode"/></div>
    </div>
</div>

                                <form id="discover-events" className="panel filters" onSubmit={search}>
    <div className="filter-heading"><div><span className="eyebrow">FIND YOUR NEXT EXPERIENCE</span><h2>Discover events</h2></div><span className="filter-hint">Filter by your interests</span></div>

                                    <label>Event name
                                        <input name="name" placeholder="Search"/>
                                    </label>

                                    <label>Venue
                                        <input name="venue" placeholder="Location"/>
                                    </label>

                                    <label>Category
                                        <select name="category">
                                            <option value="">All categories</option>
                                            {["Concert","Conference","Sports",
                                              "Theatre","Workshop"].map(c =>
                                                <option key={c}>{c}</option>
                                            )}
                                        </select>
                                    </label>

                                    <label>Minimum price
                                        <input name="min_price" type="number"
                                            min="0" step="0.01"/>
                                    </label>

                                    <label>Maximum price
                                        <input name="max_price" type="number"
                                            min="0" step="0.01"/>
                                    </label>

                                    <label>From date
                                        <input name="date_from" type="date"/>
                                    </label>

                                    <label>To date
                                        <input name="date_to" type="date"/>
                                    </label>

                                    <div className="flex items-end gap-2">
                                        <button className="primary" disabled={busy}>
                                            Search
                                        </button>

                                        <button type="reset" className="secondary"
                                            disabled={busy}
                                            onClick={() => navigate("events")}>
                                            Reset
                                        </button>
                                    </div>
                                </form>

                                <div className="section-heading"><div><span className="eyebrow">WHAT'S ON</span><h2>Upcoming events</h2></div><span className="result-count">{events.length} {events.length === 1 ? "event" : "events"}</span></div>

                                {!events.length && (
                                    <div className="panel muted">
                                        No upcoming events found.
                                    </div>
                                )}

                                <div className="event-grid">
                                    {events.map(event => (
                                        <article className="event-card" key={event.id}>
                                            <div className="event-art" data-category={event.category.toLowerCase()}>
    <span className="poster-tag">LIVE EVENTS</span>
    <div className="poster-shape" aria-hidden="true"/>
    <span className="poster-category">{event.category}</span>
    <span className="poster-code">{event.event_code}</span>
</div>

                                            <div className="event-body">
    <div className="event-meta"><span className="category-label">{event.category}</span><span className={event.seats_available > 0 ? "availability" : "availability sold-out"}>{event.seats_available > 0 ? event.seats_available + " seats left" : "Sold out"}</span></div>
    <h3>{event.name}</h3>
    <p className="event-detail"><span aria-hidden="true">◷</span>{formatDate(event.date_time)}</p>
    <p className="event-detail"><span aria-hidden="true">⌖</span>{event.venue}</p>
    <div className="event-price"><span>Per ticket</span><strong>{money(event.ticket_price)}</strong></div>

                                                <TicketPurchase event={event} now={now} busy={busy} onBook={e => book(e, event.id)}/>
                                            </div>
                                        </article>
                                    ))}
                                </div>
                            </section>
                        )}

                        {page === "bookings" && (
                            <section className="space-y-4">
                                <h2>My Bookings</h2>

                                {!bookings.length && (
                                    <div className="panel">No bookings yet.</div>
                                )}

                                {bookings.map(b => (
                                    <article className="panel booking-card space-y-3" key={b.id}>
                                        <span className="eyebrow">BOOKING #{b.id}</span>
                                        <h3>{b.event_name}</h3>
                                        <p>Tickets: {b.tickets}</p>
                                        <p>Booked: {formatDate(b.booked_at)}</p>
                                        <h2>{money(b.total_price)}</h2>
                                        <p className={"status " + b.status}>{b.status}</p>

                                        <button className="danger"
                                            disabled={busy || !canCancel(
                                                b, events.find(e => e.id === b.event_id), now
                                            )}
                                            onClick={() => cancel(b.id)}>
                                            Cancel booking
                                        </button>
                                    </article>
                                ))}
                            </section>
                        )}

                        {page === "admin" && session.user.role === "admin" && (
                            <section className="space-y-6">
                                <h2>Admin Dashboard</h2>

                                <div className="grid sm:grid-cols-2 gap-4">
                                    <div className="panel">
                                        <p className="muted">Upcoming events</p>
                                        <h1>{events.length}</h1>
                                    </div>

                                    <div className="panel">
                                        <p className="muted">Available seats</p>
                                        <h1>{events.reduce((s,e) =>
                                            s + e.seats_available, 0)}</h1>
                                    </div>
                                </div>

                                <form className="panel space-y-4"
                                    key={editing?.id || "new"}
                                    onSubmit={saveEvent}>

                                    <h2>{editing ? "Edit event" : "Create event"}</h2>

                                    <div className="grid sm:grid-cols-2 gap-4">
                                        {[
                                            ["event_code","Event code"],
                                            ["name","Event name"],
                                            ["venue","Venue"],
                                            ["category","Category"]
                                        ].map(([key,label]) => (
                                            <label key={key}>{label}
                                                <input name={key} required
                                                    defaultValue={editing?.[key] || ""}/>
                                            </label>
                                        ))}

                                        <label>Event date and time
                                            <input name="date_time"
                                                type="datetime-local" required
                                                defaultValue={localDateTime(editing?.date_time)}/>
                                        </label>

                                        <label>Ticket price
                                            <input name="ticket_price" type="number"
                                                min="0" step="0.01" required
                                                defaultValue={editing?.ticket_price ?? ""}/>
                                        </label>

                                        {!editing && (
                                            <label>Available seats
                                                <input name="seats_available"
                                                    type="number" min="0"
                                                    defaultValue="100" required/>
                                            </label>
                                        )}
                                    </div>

                                    <button className="primary" disabled={busy}>
                                        {editing ? "Save changes" : "Create event"}
                                    </button>

                                    {editing && (
                                        <button type="button" className="secondary"
                                            disabled={busy}
                                            onClick={() => setEditing(null)}>
                                            Cancel edit
                                        </button>
                                    )}
                                </form>

                                <h2>Manage events</h2>

                                {events.map(event => (
                                    <article className="panel space-y-3" key={event.id}>
                                        <h3>{event.name}</h3>
                                        <p className="muted">
                                            {event.event_code} | {event.venue} |
                                            {" "}{event.seats_available} seats
                                        </p>

                                        <div className="flex flex-wrap gap-2">
                                            <button className="secondary" disabled={busy}
                                                onClick={() => setEditing(event)}>Edit</button>

                                            <button className="danger" disabled={busy}
                                                onClick={() => deleteEvent(event.id)}>
                                                Delete
                                            </button>

                                            <form className="flex gap-2"
                                                onSubmit={e => addSeats(e,event.id)}>
                                                <input name="seats" type="number"
                                                    min="1" defaultValue="10" required/>
                                                <button className="secondary" disabled={busy}>
                                                    Add seats
                                                </button>
                                            </form>
                                        </div>
                                    </article>
                                ))}
                            </section>
                        )}
                    </>
                )}
            </main>

            <footer><div className="footer-brand eventora-footer-brand"><img src={eventoraLogo} alt="Eventora" width="390" height="110" loading="lazy" decoding="async" /></div><div>Discover. Book. Experience.</div><div className="footer-note">Demo event booking platform · No payment is collected</div></footer>
        </>
    );
}
