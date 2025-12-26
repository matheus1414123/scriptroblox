import React from 'react';
import { Card, CardContent } from './ui/card';
import { Heart, MessageSquare, Download, Eye } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';

export default function PostCard({ post }) {
  const navigate = useNavigate();

  const handleClick = () => {
    navigate(`/post/${post.id}`);
  };

  return (
    <motion.div
      whileHover={{ scale: 1.02 }}
      transition={{ duration: 0.3 }}
      data-testid={`post-card-${post.id}`}
    >
      <Card
        className="overflow-hidden cursor-pointer border border-border hover:shadow-xl transition-all duration-300 h-full"
        onClick={handleClick}
      >
        {post.cover_image && (
          <div className="aspect-video overflow-hidden bg-muted">
            <img
              src={`${process.env.REACT_APP_BACKEND_URL}/api/file/${post.cover_image.split('/').pop()}`}
              alt={post.title}
              className="w-full h-full object-cover transition-transform duration-300 hover:scale-110"
              data-testid="post-card-image"
              onError={(e) => {
                console.error('Image load error:', post.cover_image);
                e.target.style.display = 'none';
              }}
            />
          </div>
        )}
        <CardContent className="p-6 space-y-4">
          <div>
            <h3 className="text-xl font-heading font-semibold tracking-tight line-clamp-2 mb-2" data-testid="post-card-title">
              {post.title}
            </h3>
            <p className="text-sm text-muted-foreground line-clamp-2" data-testid="post-card-description">
              {post.description}
            </p>
          </div>

          {post.tags && post.tags.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {post.tags.slice(0, 3).map((tag, index) => (
                <span
                  key={index}
                  className="text-xs px-2 py-1 bg-secondary rounded-md text-secondary-foreground"
                  data-testid={`post-tag-${index}`}
                >
                  {tag}
                </span>
              ))}
            </div>
          )}

          <div className="flex items-center justify-between text-sm text-muted-foreground pt-4 border-t border-border">
            <div className="flex items-center space-x-4">
              <div className="flex items-center space-x-1" data-testid="post-favorites-count">
                <Heart className="h-4 w-4" />
                <span>{post.stats?.favorites || 0}</span>
              </div>
              <div className="flex items-center space-x-1" data-testid="post-downloads-count">
                <Download className="h-4 w-4" />
                <span>{post.stats?.downloads || 0}</span>
              </div>
              <div className="flex items-center space-x-1" data-testid="post-comments-count">
                <MessageSquare className="h-4 w-4" />
                <span>{post.stats?.comments || 0}</span>
              </div>
              <div className="flex items-center space-x-1" data-testid="post-views-count">
                <Eye className="h-4 w-4" />
                <span>{post.stats?.views || 0}</span>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}