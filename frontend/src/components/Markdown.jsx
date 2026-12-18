import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

// GitHub-flavoured Markdown (tables, strikethrough, task lists). Wide tables scroll sideways instead of breaking the layout.
const components = { table: (props) => <div className="overflow-x-auto"><table {...props} /></div> };

export default function Markdown({ children, style }) {
  return (
    <div className="md" style={style}>
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>{children}</ReactMarkdown>
    </div>
  );
}
