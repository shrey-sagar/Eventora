export async function api(path, options = {}, token = "") {
    const headers = {
        "Content-Type": "application/json",
        ...options.headers
    };

    if (token) {
        headers.Authorization = `Bearer ${token}`;
    }

    const response = await fetch(`/api${path}`, {
        ...options,
        headers
    });

    if (response.status === 204) return null;

    const data = await response.json().catch(() => null);

    if (!response.ok) {
        let message = data?.detail || "Request failed.";

        if (Array.isArray(message)) {
            message = message.map(item =>
                `${item.loc.at(-1)}: ${item.msg}`
            ).join("; ");
        }

        const error = new Error(message);
        error.status = response.status;
        throw error;
    }

    return data;
}
