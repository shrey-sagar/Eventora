import test from "node:test";
import assert from "node:assert/strict";
import { canBook, canCancel } from "../src/rules.js";

const now = Date.parse("2026-12-13T10:00:00Z");

const event = {
    date_time: "2026-12-25T12:30:00Z",
    seats_available: 10
};

test("Upcoming event with seats can be booked", () => {
    assert.equal(canBook(event, now), true);
});

test("Sold-out event cannot be booked", () => {
    assert.equal(canBook({...event, seats_available: 0}, now), false);
});

test("Past event cannot be booked", () => {
    assert.equal(canBook({
        ...event, date_time: "2026-12-01T10:00:00Z"
    }, now), false);
});

test("Confirmed upcoming booking can be cancelled", () => {
    assert.equal(canCancel({status: "confirmed"}, event, now), true);
});

test("Cancelled booking cannot be cancelled again", () => {
    assert.equal(canCancel({status: "cancelled"}, event, now), false);
});

test("Booking for a started event cannot be cancelled", () => {
    assert.equal(canCancel({status: "confirmed"}, null, now), false);
});
