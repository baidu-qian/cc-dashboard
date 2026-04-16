interface StatusBubbleProps {
  text: string;
  status: string;
}

function StatusBubble({ text, status }: StatusBubbleProps) {
  return (
    <div className={`status-bubble status-bubble--${status}`}>
      <span className="status-bubble__text">{text}</span>
    </div>
  );
}

export default StatusBubble;
