import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { useAuth } from '../contexts/AuthContext';
import { Button } from '../components/ui/button';
import { Card, CardContent } from '../components/ui/card';
import { Textarea } from '../components/ui/textarea';
import { Heart, Download, Eye, MessageSquare, Share2, ArrowLeft, Edit, Trash2, Check, X } from 'lucide-react';
import { toast } from 'sonner';
import ReactPlayer from 'react-player';
import { motion } from 'framer-motion';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function PostDetail() {
  const { id } = useParams();
  const { user, token, getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const [post, setPost] = useState(null);
  const [comments, setComments] = useState([]);
  const [newComment, setNewComment] = useState('');
  const [replyingTo, setReplyingTo] = useState(null);
  const [editingComment, setEditingComment] = useState(null);
  const [editContent, setEditContent] = useState('');
  const [isFavorited, setIsFavorited] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchPost();
    fetchComments();
    incrementView();
  }, [id]);

  useEffect(() => {
    if (user && post) {
      setIsFavorited(user.favorites?.includes(post.id) || false);
    }
  }, [user, post]);

  const fetchPost = async () => {
    try {
      const response = await axios.get(`${API}/posts/${id}`);
      setPost(response.data);
    } catch (error) {
      toast.error('Post não encontrado');
      navigate('/');
    } finally {
      setLoading(false);
    }
  };

  const fetchComments = async () => {
    try {
      const response = await axios.get(`${API}/posts/${id}/comments`);
      setComments(response.data);
    } catch (error) {
      console.error('Failed to fetch comments:', error);
    }
  };

  const incrementView = async () => {
    try {
      await axios.post(`${API}/posts/${id}/view`);
    } catch (error) {
      console.error('Failed to increment view:', error);
    }
  };

  const handleDownload = async (file) => {
    try {
      await axios.post(`${API}/posts/${id}/download`);
      
      // Extract filename from filepath
      const filename = file.filepath.split('/').pop();
      
      // Use the new download endpoint that forces download
      const downloadUrl = `${process.env.REACT_APP_BACKEND_URL}/api/download/${filename}`;
      
      // Create a temporary link and trigger download
      const link = document.createElement('a');
      link.href = downloadUrl;
      link.download = file.filename;
      link.style.display = 'none';
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      
      toast.success('Download iniciado!');
      // Refresh post to update stats
      fetchPost();
    } catch (error) {
      toast.error('Erro ao fazer download');
    }
  };

  const toggleFavorite = async () => {
    if (!user) {
      toast.error('Faça login para favoritar');
      return;
    }

    try {
      const response = await axios.post(`${API}/posts/${id}/favorite`, {}, getAuthHeaders());
      setIsFavorited(response.data.favorited);
      toast.success(response.data.favorited ? 'Adicionado aos favoritos!' : 'Removido dos favoritos');
      fetchPost();
    } catch (error) {
      toast.error('Erro ao favoritar');
    }
  };

  const handleCommentSubmit = async (e) => {
    e.preventDefault();
    if (!user) {
      toast.error('Faça login para comentar');
      return;
    }

    try {
      await axios.post(
        `${API}/posts/${id}/comments`,
        {
          content: newComment,
          parent_comment_id: replyingTo
        },
        getAuthHeaders()
      );
      setNewComment('');
      setReplyingTo(null);
      fetchComments();
      fetchPost();
      toast.success('Comentário adicionado!');
    } catch (error) {
      toast.error('Erro ao adicionar comentário');
    }
  };

  const handleEditComment = async (commentId) => {
    try {
      await axios.put(
        `${API}/comments/${commentId}?content=${encodeURIComponent(editContent)}`,
        {},
        getAuthHeaders()
      );
      setEditingComment(null);
      setEditContent('');
      fetchComments();
      toast.success('Comentário atualizado!');
    } catch (error) {
      toast.error('Erro ao editar comentário');
    }
  };

  const handleDeleteComment = async (commentId) => {
    if (!window.confirm('Tem certeza que deseja deletar este comentário?')) {
      return;
    }

    try {
      await axios.delete(`${API}/comments/${commentId}`, getAuthHeaders());
      fetchComments();
      fetchPost();
      toast.success('Comentário deletado!');
    } catch (error) {
      toast.error('Erro ao deletar comentário');
    }
  };

  const handleShare = async () => {
    try {
      // Try Clipboard API first
      await navigator.clipboard.writeText(window.location.href);
      toast.success('Link copiado!');
    } catch (error) {
      // Fallback: create temporary input and copy
      try {
        const input = document.createElement('input');
        input.value = window.location.href;
        input.style.position = 'fixed';
        input.style.opacity = '0';
        document.body.appendChild(input);
        input.select();
        document.execCommand('copy');
        document.body.removeChild(input);
        toast.success('Link copiado!');
      } catch (fallbackError) {
        // Last resort: show the link
        toast.info(`Link: ${window.location.href}`, {
          duration: 5000
        });
      }
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-pulse text-xl">Carregando...</div>
      </div>
    );
  }

  if (!post) return null;

  const videoFile = post.files?.find(f => f.file_type === 'video');
  const hasYoutubeVideo = post.youtube_url && post.youtube_url.trim() !== '';
  
  // Extract YouTube video ID
  const getYoutubeId = (url) => {
    if (!url) return null;
    const regExp = /^.*(youtu.be\/|v\/|u\/\w\/|embed\/|watch\?v=|&v=)([^#&?]*).*/;
    const match = url.match(regExp);
    return (match && match[2].length === 11) ? match[2] : null;
  };
  
  const youtubeId = hasYoutubeVideo ? getYoutubeId(post.youtube_url) : null;

  return (
    <div className="min-h-screen py-12 px-6" data-testid="post-detail-page">
      <div className="max-w-7xl mx-auto">
        <Button
          variant="ghost"
          onClick={() => navigate('/')}
          className="mb-6"
          data-testid="back-btn"
        >
          <ArrowLeft className="h-4 w-4 mr-2" />
          Voltar
        </Button>

        <div className="grid grid-cols-1 gap-12">
          {/* Main Content - Full Width */}
          <div className="space-y-8">
            {/* Video or Cover Image */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6 }}
            >
              {youtubeId ? (
                <div className="aspect-video bg-black rounded-xl overflow-hidden" data-testid="youtube-player">
                  <iframe
                    width="100%"
                    height="100%"
                    src={`https://www.youtube.com/embed/${youtubeId}?rel=0&modestbranding=1`}
                    title="YouTube video player"
                    frameBorder="0"
                    allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
                    allowFullScreen
                    style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: '100%' }}
                  />
                </div>
              ) : videoFile ? (
                <div className="aspect-video bg-black rounded-xl overflow-hidden" data-testid="video-player">
                  <video
                    src={`${process.env.REACT_APP_BACKEND_URL}/api/file/${videoFile.filepath.split('/').pop()}`}
                    controls
                    width="100%"
                    height="100%"
                    className="w-full h-full"
                  />
                </div>
              ) : post.cover_image ? (
                <img
                  src={`${process.env.REACT_APP_BACKEND_URL}/api/file/${post.cover_image.split('/').pop()}`}
                  alt={post.title}
                  className="w-full rounded-xl"
                  data-testid="cover-image"
                />
              ) : null}
            </motion.div>

            {/* Title and Description */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: 0.2 }}
              className="space-y-4"
            >
              <h1 className="text-4xl md:text-5xl font-heading font-bold tracking-tight" data-testid="post-title">
                {post.title}
              </h1>
              
              <div className="flex items-center space-x-6 text-sm text-muted-foreground">
                <div className="flex items-center space-x-2" data-testid="post-stats">
                  <Eye className="h-4 w-4" />
                  <span>{post.stats?.views || 0} visualizações</span>
                </div>
                <div className="flex items-center space-x-2">
                  <Download className="h-4 w-4" />
                  <span>{post.stats?.downloads || 0} downloads</span>
                </div>
                <div className="flex items-center space-x-2">
                  <Heart className="h-4 w-4" />
                  <span>{post.stats?.favorites || 0} favoritos</span>
                </div>
                <div className="flex items-center space-x-2">
                  <MessageSquare className="h-4 w-4" />
                  <span>{post.stats?.comments || 0} comentários</span>
                </div>
              </div>

              {post.tags && post.tags.length > 0 && (
                <div className="flex flex-wrap gap-2">
                  {post.tags.map((tag, index) => (
                    <span
                      key={index}
                      className="text-sm px-3 py-1 bg-secondary rounded-md text-secondary-foreground"
                      data-testid={`post-detail-tag-${index}`}
                    >
                      {tag}
                    </span>
                  ))}
                </div>
              )}

              <div className="prose dark:prose-invert max-w-none">
                <p className="text-base leading-relaxed whitespace-pre-wrap" data-testid="post-description">
                  {post.description}
                </p>
              </div>
            </motion.div>
          </div>

          {/* Comments Section and Sidebar Side by Side */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-12">
            {/* Comments Section */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: 0.4 }}
              className="lg:col-span-2 space-y-6"
            >
              <h2 className="text-2xl font-heading font-semibold">Comentários</h2>

              {user ? (
                <form onSubmit={handleCommentSubmit} className="space-y-4" data-testid="comment-form">
                  <Textarea
                    placeholder={replyingTo ? "Escreva sua resposta..." : "Escreva um comentário..."}
                    value={newComment}
                    onChange={(e) => setNewComment(e.target.value)}
                    required
                    data-testid="comment-input"
                  />
                  <div className="flex items-center space-x-2">
                    <Button
                      type="submit"
                      className="bg-[hsl(var(--brand-accent))] hover:bg-[hsl(var(--brand-accent-hover))]"
                      data-testid="submit-comment-btn"
                    >
                      Comentar
                    </Button>
                    {replyingTo && (
                      <Button
                        type="button"
                        variant="outline"
                        onClick={() => setReplyingTo(null)}
                        data-testid="cancel-reply-btn"
                      >
                        Cancelar resposta
                      </Button>
                    )}
                  </div>
                </form>
              ) : (
                <p className="text-muted-foreground" data-testid="login-to-comment-message">
                  Faça login para comentar
                </p>
              )}

              <div className="space-y-4">
                {comments.map((comment) => (
                  <Card key={comment.id} data-testid={`comment-${comment.id}`}>
                    <CardContent className="p-6 space-y-4">
                      <div className="flex items-start justify-between">
                        <div>
                          <p className="font-semibold">{comment.username}</p>
                          <p className="text-sm text-muted-foreground">
                            {new Date(comment.created_at).toLocaleString('pt-BR')}
                            {comment.edited_at && ' (editado)'}
                          </p>
                        </div>
                        <div className="flex items-center space-x-2">
                          {user && comment.user_id === user.id && (
                            <>
                              <Button
                                variant="ghost"
                                size="sm"
                                onClick={() => {
                                  setEditingComment(comment.id);
                                  setEditContent(comment.content);
                                }}
                                data-testid={`edit-comment-btn-${comment.id}`}
                              >
                                <Edit className="h-4 w-4" />
                              </Button>
                              <Button
                                variant="ghost"
                                size="sm"
                                onClick={() => handleDeleteComment(comment.id)}
                                data-testid={`delete-comment-btn-${comment.id}`}
                              >
                                <Trash2 className="h-4 w-4" />
                              </Button>
                            </>
                          )}
                          {user && comment.user_id !== user.id && (
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => {
                                setReplyingTo(comment.id);
                                window.scrollTo({ top: 0, behavior: 'smooth' });
                              }}
                              data-testid={`reply-comment-btn-${comment.id}`}
                            >
                              Responder
                            </Button>
                          )}
                        </div>
                      </div>
                      
                      {editingComment === comment.id ? (
                        <div className="space-y-2">
                          <Textarea
                            value={editContent}
                            onChange={(e) => setEditContent(e.target.value)}
                            data-testid={`edit-comment-input-${comment.id}`}
                          />
                          <div className="flex space-x-2">
                            <Button
                              size="sm"
                              onClick={() => handleEditComment(comment.id)}
                              className="bg-[hsl(var(--brand-accent))]"
                              data-testid={`save-edit-btn-${comment.id}`}
                            >
                              <Check className="h-4 w-4 mr-1" />
                              Salvar
                            </Button>
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => {
                                setEditingComment(null);
                                setEditContent('');
                              }}
                              data-testid={`cancel-edit-btn-${comment.id}`}
                            >
                              <X className="h-4 w-4 mr-1" />
                              Cancelar
                            </Button>
                          </div>
                        </div>
                      ) : (
                        <p className="whitespace-pre-wrap">{comment.content}</p>
                      )}

                      {/* Replies */}
                      {comment.replies && comment.replies.length > 0 && (
                        <div className="ml-6 mt-4 space-y-4 border-l-2 border-border pl-6">
                          {comment.replies.map((reply) => (
                            <div key={reply.id} className="space-y-2" data-testid={`reply-${reply.id}`}>
                              <div className="flex items-start justify-between">
                                <div>
                                  <p className="font-semibold text-sm">{reply.username}</p>
                                  <p className="text-xs text-muted-foreground">
                                    {new Date(reply.created_at).toLocaleString('pt-BR')}
                                    {reply.edited_at && ' (editado)'}
                                  </p>
                                </div>
                                {user && reply.user_id === user.id && (
                                  <div className="flex items-center space-x-1">
                                    <Button
                                      variant="ghost"
                                      size="sm"
                                      onClick={() => {
                                        setEditingComment(reply.id);
                                        setEditContent(reply.content);
                                      }}
                                      data-testid={`edit-reply-btn-${reply.id}`}
                                    >
                                      <Edit className="h-3 w-3" />
                                    </Button>
                                    <Button
                                      variant="ghost"
                                      size="sm"
                                      onClick={() => handleDeleteComment(reply.id)}
                                      data-testid={`delete-reply-btn-${reply.id}`}
                                    >
                                      <Trash2 className="h-3 w-3" />
                                    </Button>
                                  </div>
                                )}
                              </div>
                              
                              {editingComment === reply.id ? (
                                <div className="space-y-2">
                                  <Textarea
                                    value={editContent}
                                    onChange={(e) => setEditContent(e.target.value)}
                                    className="text-sm"
                                    data-testid={`edit-reply-input-${reply.id}`}
                                  />
                                  <div className="flex space-x-2">
                                    <Button
                                      size="sm"
                                      onClick={() => handleEditComment(reply.id)}
                                      className="bg-[hsl(var(--brand-accent))]"
                                      data-testid={`save-reply-edit-btn-${reply.id}`}
                                    >
                                      <Check className="h-3 w-3 mr-1" />
                                      Salvar
                                    </Button>
                                    <Button
                                      size="sm"
                                      variant="outline"
                                      onClick={() => {
                                        setEditingComment(null);
                                        setEditContent('');
                                      }}
                                      data-testid={`cancel-reply-edit-btn-${reply.id}`}
                                    >
                                      <X className="h-3 w-3 mr-1" />
                                      Cancelar
                                    </Button>
                                  </div>
                                </div>
                              ) : (
                                <p className="text-sm whitespace-pre-wrap">{reply.content}</p>
                              )}
                            </div>
                          ))}
                        </div>
                      )}
                    </CardContent>
                  </Card>
                ))}
              </div>
            </motion.div>

            {/* Sidebar - Next to Comments */}
            <div className="lg:col-span-1">
              <div className="space-y-6 lg:sticky lg:top-32">
                {/* Actions */}
                <Card>
                  <CardContent className="p-6 space-y-4">
                    <Button
                      onClick={toggleFavorite}
                      variant={isFavorited ? "default" : "outline"}
                      className="w-full"
                      data-testid="favorite-btn"
                    >
                      <Heart className={`h-4 w-4 mr-2 ${isFavorited ? 'fill-current' : ''}`} />
                      {isFavorited ? 'Favoritado' : 'Favoritar'}
                    </Button>

                    <Button
                      onClick={handleShare}
                      variant="outline"
                      className="w-full"
                      data-testid="share-btn"
                    >
                      <Share2 className="h-4 w-4 mr-2" />
                      Compartilhar
                    </Button>
                  </CardContent>
                </Card>

                {/* Files */}
                {post.files && post.files.length > 0 && (
                  <Card>
                    <CardContent className="p-6 space-y-4">
                      <h3 className="font-heading font-semibold text-lg">Arquivos</h3>
                      <div className="space-y-2">
                        {post.files.map((file, index) => (
                          <Button
                            key={index}
                            variant="outline"
                            className="w-full justify-start"
                            onClick={() => handleDownload(file)}
                            data-testid={`download-file-btn-${index}`}
                          >
                            <Download className="h-4 w-4 mr-2" />
                            <span className="truncate">{file.filename}</span>
                          </Button>
                        ))}
                      </div>
                    </CardContent>
                  </Card>
                )}

                {/* Admin Info */}
                <Card>
                  <CardContent className="p-6 space-y-2">
                    <h3 className="font-heading font-semibold text-lg">Admin</h3>
                    <p className="text-muted-foreground">{post.author_username}</p>
                    <p className="text-sm text-muted-foreground">
                      Publicado em {new Date(post.created_at).toLocaleDateString('pt-BR')}
                    </p>
                  </CardContent>
                </Card>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}