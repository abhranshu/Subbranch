export default function AddDeviceModal({
  addDeviceOpen,
  setAddDeviceOpen,
  newDevName, setNewDevName,
  newDevRole, setNewDevRole,
  newDevLoc, setNewDevLoc,
  addDevLoading,
  onSubmit,
}) {
  if (!addDeviceOpen) return null;

  return (
    <div className="modal-overlay" onClick={(e) => { if (e.target === e.currentTarget) setAddDeviceOpen(false); }}>
      <div className="modal-box">
        <div className="modal-title">⊕ Register New IoT Device</div>
        <div className="modal-sub">Add a new device to the defense network — saved directly to Supabase.</div>
        <form onSubmit={onSubmit}>
          <label className="modal-label">Device Name</label>
          <input
            className="modal-input"
            placeholder="e.g. Bunker Sensor Alpha"
            value={newDevName}
            onChange={(e) => setNewDevName(e.target.value)}
            required
          />
          <label className="modal-label">Role</label>
          <select className="modal-select" value={newDevRole} onChange={(e) => setNewDevRole(e.target.value)}>
            <option value="SENSOR">SENSOR</option>
            <option value="CAMERA">CAMERA</option>
            <option value="RADAR">RADAR</option>
            <option value="LOCK">LOCK</option>
            <option value="DRONE">DRONE</option>
            <option value="HUB">HUB</option>
            <option value="COMM">COMM</option>
            <option value="OTHER">OTHER</option>
          </select>
          <label className="modal-label">Location</label>
          <input
            className="modal-input"
            placeholder="e.g. NORTH GATE ZONE 3"
            value={newDevLoc}
            onChange={(e) => setNewDevLoc(e.target.value)}
            required
          />
          <div className="modal-actions">
            <button type="button" className="modal-cancel" onClick={() => setAddDeviceOpen(false)}>Cancel</button>
            <button
              type="submit"
              className="btn btn-primary"
              style={{ width: "auto", padding: "10px 24px" }}
              disabled={addDevLoading}
            >
              {addDevLoading ? "Saving..." : "Add Device"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
