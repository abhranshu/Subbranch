export default function Toast({ toast }) {
  if (!toast) return null;
  return (
    <div className="toast">
      <span style={{ fontSize: 16 }}>{toast.icon}</span>
      <span>{toast.msg}</span>
    </div>
  );
}
